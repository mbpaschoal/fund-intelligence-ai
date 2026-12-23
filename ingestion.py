"""Local ingestion for bounded synthetic document templates."""

import base64
from contextlib import closing
import csv
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import unicodedata
import zipfile


ROOT = Path(__file__).resolve().parent
MAX_INPUT = 8 * 1024 * 1024
MAX_PIXELS = 5_000_000
MAX_PAGES = 6
MAX_ROWS = 100
MAX_COLUMNS = 24
MAX_MEMORY = 512 * 1024 * 1024
BASE = ("id", "kind", "fund", "investor", "currency", "period", "date")
MONEY = ("opening", "closing", "adjustments", "fees", "expenses", "gains", "losses",
         "commitment", "prior_called", "amount")
ALIASES = {
    "id": ("identificador",), "kind": ("tipo", "type", "document type", "tipo de documento"),
    "fund": ("fundo",), "investor": ("investidor",), "currency": ("moeda",),
    "period": ("periodo", "trimestre", "quarter"), "date": ("data",),
    "opening": ("saldo inicial",), "closing": ("saldo final",), "adjustments": ("ajustes",),
    "fees": ("taxas",), "expenses": ("despesas",), "gains": ("ganhos",),
    "losses": ("perdas",), "commitment": ("compromisso",),
    "prior_called": ("aportes anteriores", "capital chamado anteriormente"),
    "amount": ("valor", "montante"), "ref": ("referencia", "reference", "call id"),
    "expected_ids": ("ids esperados", "expected ids"),
}
KINDS = {
    "statement": ("extrato", "capital statement", "extrato de capital"),
    "call": ("chamada", "capital call", "chamada de capital"),
    "distribution": ("distribuicao", "aviso de distribuicao"),
    "settlement": ("liquidacao", "liquidacao de chamada", "call settlement"),
}
EXTENSIONS = {".csv", ".xlsx", ".pdf", ".png", ".jpg", ".jpeg"}


def _label(text):
    folded = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(ch for ch in folded if not unicodedata.combining(ch)).split())


FIELDS = {alias: key for key, names in ALIASES.items() for alias in (key, *names)}
TYPES = {alias: key for key, names in KINDS.items() for alias in (key, *names)}


def _field_value(field, value):
    text = value.strip()
    if (len(text) > 300 or any(unicodedata.category(char).startswith("C") for char in text)
            or re.search(r"(?i)\b[a-z][a-z0-9+.-]*://", text)):
        raise ValueError("Campo contém conteúdo fora do formato suportado.")
    if text.startswith(("=", "+", "@", "-")) and not (
        field in MONEY and re.fullmatch(r"-[0-9]{1,14}(?:[.,][0-9]{1,2})?", text)
    ):
        raise ValueError("Fórmulas e conteúdos ativos são proibidos.")
    if field in MONEY and re.fullmatch(r"-?[0-9]{1,14}(?:[.,][0-9]{1,2})?", text):
        return format(Decimal(text.replace(",", ".")), ".2f"), True
    if field == "kind":
        kind = TYPES.get(_label(text))
        return (kind, True) if kind else ("", False)
    if field == "currency":
        return text.upper(), text.upper() in {"USD", "EUR", "BRL"}
    if field == "period":
        return text.upper(), bool(re.fullmatch(r"20[0-9]{2}-Q[1-4]", text.upper()))
    if field == "date":
        for pattern in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(text, pattern).date().isoformat(), True
            except ValueError:
                pass
        return text, False
    return text, bool(text) and field not in MONEY


def _record(values, text, title="", reliability="high"):
    record = {}
    confidence = {}
    for field, value in values.items():
        parsed, valid = _field_value(field, value)
        record[field] = parsed
        confidence[field] = reliability if valid else "low"
    kind = record.get("kind")
    if title and kind and kind != title:
        raise ValueError("Tipos de documento conflitantes.")
    if not kind and "kind" not in values:
        kind = title
        if not kind:
            if values.get("ref"):
                kind = "settlement"
            elif "opening" in values or "closing" in values:
                kind = "statement"
        if kind:
            record["kind"] = kind
            confidence["kind"] = "medium" if reliability != "low" else "low"
    required = BASE + {
        "statement": ("opening", "closing"), "settlement": ("ref", "amount"),
        "distribution": ("amount",), "call": ("amount",),
    }.get(kind, ())
    for field in required:
        record.setdefault(field, "")
        confidence.setdefault(field, "low")
    record["text"] = text[:8_000]
    record["confidence"] = confidence
    return record


def _scan_text(text, reliability="high"):
    if len(text) > 32_000:
        raise ValueError("Página excede o limite de texto.")
    values = {}
    title = ""
    recognized = set()
    for line in map(str.strip, text.splitlines()):
        label, sep, value = line.partition(":")
        field = FIELDS.get(_label(label)) if sep else None
        if field:
            if field in values:
                raise ValueError("Rótulo duplicado na página.")
            values[field] = value
            recognized.add(line)
        elif not sep and (kind := TYPES.get(_label(line))):
            if title and title != kind:
                raise ValueError("Tipos de documento conflitantes.")
            title = kind
            recognized.add(line)
    return _record(values, text, title, reliability), recognized


def parse_text(text: str) -> dict:
    """Parse one synthetic page with disambiguated PT/EN labels."""
    return _scan_text(text)[0]


def _table(rows, sheet=""):
    rows = iter(rows)
    headers = next(rows, ())
    columns = [FIELDS.get(_label(str(header))) for header in headers]
    if not columns or None in columns or len(columns) > MAX_COLUMNS or len(set(columns)) != len(columns):
        raise ValueError("Cabeçalho vazio, inválido ou duplicado.")
    records = []
    for line_number, row in enumerate(rows, 2):
        if line_number > MAX_ROWS + 1 or len(row) != len(columns):
            raise ValueError("Tabela excede os limites ou tem colunas irregulares.")
        values = {field: str(value) for field, value in zip(columns, row) if value is not None}
        if any(value.strip() for value in values.values()):
            text = "\n".join(f"{key}: {value}" for key, value in values.items())
            record = _record(values, text)
            record["page"] = f"{sheet}!{line_number}" if sheet else str(line_number)
            records.append(record)
    if not records:
        raise ValueError("Tabela sem registros.")
    return records


def _csv(data):
    text = data.decode("utf-8-sig")
    if any(ord(ch) < 32 and ch not in "\n\r\t" for ch in text):
        raise ValueError("CSV deve conter apenas texto UTF-8.")
    csv.field_size_limit(300)
    header = text.partition("\n")[0]
    separator = ";" if ";" in header and "," not in header else ","
    return _table(csv.reader(StringIO(text, newline=""), delimiter=separator, strict=True))


def _xlsx(data):
    from defusedxml.ElementTree import fromstring
    from openpyxl import load_workbook
    from openpyxl.utils.cell import column_index_from_string

    with zipfile.ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        if len(entries) > 40 or sum(item.file_size for item in entries) > 8 * MAX_INPUT:
            raise ValueError("Planilha excede o limite de conteúdo descompactado.")
        names = set()
        for item in entries:
            name = item.filename
            if (not re.fullmatch(r"[A-Za-z0-9_.\[\]/-]+", name) or name.startswith("/")
                    or ".." in name.split("/") or item.flag_bits & 1 or name in names
                    or item.file_size > 2 * MAX_INPUT or not name.endswith((".xml", ".rels"))
                    or item.file_size > 200 * max(item.compress_size, 1)):
                raise ValueError("Pacote XLSX contém item fora do escopo.")
            names.add(name)
            tree = fromstring(archive.read(item), forbid_dtd=True)
            for element in tree.iter():
                tag = element.tag.rsplit("}", 1)[-1]
                if tag in {"f", "definedName", "hyperlink", "externalReference", "oleObject"}:
                    raise ValueError("Fórmulas, links e objetos incorporados são proibidos.")
                if tag == "Relationship":
                    allowed = {"officeDocument", "worksheet", "styles", "theme", "sharedStrings",
                               "core-properties", "extended-properties"}
                    target = element.get("Target", "")
                    if (element.get("TargetMode") not in {None, "Internal"}
                            or element.get("Type", "").rsplit("/", 1)[-1] not in allowed
                            or not re.fullmatch(r"[A-Za-z0-9_.\[\]/-]+", target)
                            or ".." in target.split("/")):
                        raise ValueError("Relacionamento XLSX fora do escopo.")
                if tag in {"c", "row"}:
                    reference = element.get("r", "")
                    match = re.fullmatch(r"([A-Z]{0,3})([1-9][0-9]{0,4})", reference)
                    if (not match or int(match[2]) > MAX_ROWS + 1
                            or (tag == "c" and (not match[1] or column_index_from_string(match[1]) > MAX_COLUMNS))):
                        raise ValueError("Planilha excede o limite de linhas ou colunas.")
    workbook = load_workbook(BytesIO(data), read_only=True, keep_links=False, data_only=False)
    try:
        if len(workbook.worksheets) != 1 or len(workbook.sheetnames) != 1:
            raise ValueError("Envie uma planilha com uma única folha.")
        sheet = workbook.worksheets[0]
        sheet.reset_dimensions()
        rows = sheet.iter_rows(max_col=MAX_COLUMNS, values_only=True)
        header = list(next(rows, ()))
        while header and header[-1] is None:
            header.pop()
        def populated_rows():
            for row in rows:
                if any(value is not None for value in row[len(header):]):
                    raise ValueError("Valores fora do cabeçalho.")
                yield tuple(
                    value.date().isoformat() if isinstance(value, datetime)
                    else value.isoformat() if isinstance(value, date) else value
                    for value in row[:len(header)]
                )
        from itertools import chain
        title, _ = _field_value("fund", sheet.title)
        return _table(chain([header], populated_rows()), title)
    finally:
        workbook.close()


def _image_size(width, height):
    if width < 1 or height < 1 or width * height > MAX_PIXELS or max(width, height) > 4_000:
        raise ValueError("Dimensões de imagem excedem o limite.")


def _preview(image, boxes):
    from PIL import Image, ImageDraw

    highlighted = image.convert("RGBA")
    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)
    for x0, y0, x1, y1 in boxes:
        draw.rectangle((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)),
                       fill=(255, 211, 0, 54), outline=(210, 125, 0, 230), width=2)
    highlighted = Image.alpha_composite(highlighted, overlay).convert("RGB")
    highlighted.thumbnail((1_000, 1_200))
    result = BytesIO()
    highlighted.save(result, format="PNG")
    return base64.b64encode(result.getvalue()).decode("ascii")


def _ocr(image):
    from tesserocr import PyTessBaseAPI, RIL, PSM

    with PyTessBaseAPI(path=str(ROOT / "models"), lang="por", psm=PSM.SINGLE_BLOCK) as api:
        api.SetImage(image.convert("RGB"))
        api.Recognize()
        current = api.GetIterator()
        if current is None:
            return _scan_text("", "low")[0], []
        lines = []
        while True:
            line = (current.GetUTF8Text(RIL.TEXTLINE) or "").strip()
            box = current.BoundingBox(RIL.TEXTLINE)
            lines.append((line, box, current.Confidence(RIL.TEXTLINE)))
            if not current.Next(RIL.TEXTLINE):
                break
    record, recognized = _scan_text("\n".join(line for line, _, _ in lines), "medium")
    for line, _, score in lines:
        field = FIELDS.get(_label(line.partition(":")[0]))
        if field in record["confidence"] and score < 70:
            record["confidence"][field] = "low"
    return record, [box for line, box, _ in lines if line in recognized and box]


def _pdf(data):
    import math
    import pypdfium2 as pdfium

    records = []
    with pdfium.PdfDocument(data) as document:
        if not 1 <= len(document) <= MAX_PAGES:
            raise ValueError("PDF deve ter de uma a seis páginas.")
        for index in range(len(document)):
            with closing(document[index]) as page:
                width, height = page.get_size()
                scale = 2.2
                _image_size(math.ceil(width * scale), math.ceil(height * scale))
                with closing(page.render(scale=scale)) as bitmap, closing(page.get_textpage()) as textpage:
                    image = bitmap.to_pil()
                    if textpage.count_chars() > 32_000:
                        raise ValueError("Página excede o limite de texto.")
                    content = textpage.get_text_bounded()
                    record, recognized = _scan_text(content)
                    if not content.strip():
                        record, boxes = _ocr(image)
                    else:
                        positions = bitmap.get_posconv(page)
                        boxes = []
                        for line in sorted(recognized):
                            with closing(textpage.search(line)) as search:
                                match = search.get_next()
                                if not match:
                                    continue
                                start, count = match
                                metrics = [textpage.get_charbox(i) for i in range(start, start + count)]
                                x0, y0 = positions.to_bitmap(min(box[0] for box in metrics),
                                                             min(box[1] for box in metrics))
                                x1, y1 = positions.to_bitmap(max(box[2] for box in metrics),
                                                             max(box[3] for box in metrics))
                                boxes.append((x0, y0, x1, y1))
                    record["page"] = str(index + 1)
                    record["preview"] = _preview(image, boxes)
                    records.append(record)
    return records


def _picture(data, extension):
    from PIL import Image

    expected = "PNG" if extension == ".png" else "JPEG"
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    with Image.open(BytesIO(data), formats=[expected]) as image:
        _image_size(*image.size)
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("Envie uma imagem com um único quadro.")
        record, boxes = _ocr(image)
        record["page"] = "1"
        record["preview"] = _preview(image, boxes)
    return [record]


def _deny_network_linux():
    import ctypes
    import errno

    library = ctypes.CDLL("libseccomp.so.2")
    library.seccomp_init.argtypes = [ctypes.c_uint32]
    library.seccomp_init.restype = ctypes.c_void_p
    library.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    library.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    library.seccomp_load.argtypes = [ctypes.c_void_p]
    library.seccomp_release.argtypes = [ctypes.c_void_p]
    context = library.seccomp_init(0x7FFF0000)
    if not context:
        raise RuntimeError("Filtro de rede indisponível.")
    try:
        for name in (b"socket", b"socketpair", b"io_uring_setup", b"socketcall", b"execve", b"execveat"):
            syscall = library.seccomp_syscall_resolve_name(name)
            if syscall >= 0 and library.seccomp_rule_add(context, 0x00050000 | errno.EPERM, syscall, 0):
                raise RuntimeError("Filtro de rede indisponível.")
        if library.seccomp_load(context):
            raise RuntimeError("Filtro de rede indisponível.")
    finally:
        library.seccomp_release(context)


def _worker(extension):
    import resource

    # No image expressions in this dedicated document process.
    sys.modules["PIL.ImageMath"] = None
    resource.setrlimit(resource.RLIMIT_CPU, (12, 13))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY, MAX_MEMORY))
        _deny_network_linux()

    def audit(event, args):
        if event.startswith(("socket.", "subprocess.", "os.exec", "os.posix_spawn", "os.fork", "os.system")):
            raise PermissionError("Rede e execução indisponíveis.")
    sys.addaudithook(audit)
    data = sys.stdin.buffer.read(MAX_INPUT + 1)
    if not 1 <= len(data) <= MAX_INPUT:
        raise ValueError("Tamanho do arquivo fora do limite.")
    if extension == ".csv":
        return _csv(data)
    if extension == ".xlsx":
        return _xlsx(data)
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Arquivo incompatível com a extensão PDF.")
        return _pdf(data)
    if extension in {".png", ".jpg", ".jpeg"}:
        return _picture(data, extension)
    raise ValueError("Formato fora do escopo.")


def _monitor_memory(process, stop):
    while not stop.wait(0.10):
        result = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(process.pid)],
                                capture_output=True, timeout=1, check=False)
        if result.stdout.strip().isdigit() and int(result.stdout) * 1024 > MAX_MEMORY:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            return


def ingest(name: str, data: bytes) -> list[dict]:
    """Read supported synthetic files without accepting a filesystem path."""
    if not isinstance(name, str) or not re.fullmatch(r"[\w .()-]{1,120}", name) or name.startswith((".", " ")):
        raise ValueError("Nome de arquivo inválido.")
    extension = Path(name).suffix.lower()
    if extension not in EXTENSIONS:
        raise ValueError("Formato fora do escopo.")
    if not isinstance(data, bytes) or not 1 <= len(data) <= MAX_INPUT:
        raise ValueError("Tamanho do arquivo fora do limite.")
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), extension]
    if sys.platform == "darwin":
        profile = "(version 1) (allow default) (deny network*) (deny process-fork)"
        command = ["/usr/bin/sandbox-exec", "-p", profile, *command]
    elif not sys.platform.startswith("linux"):
        raise ValueError("Isolamento do importador indisponível nesta plataforma.")
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, cwd=ROOT,
                              env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin"}) as process:
            stopped = threading.Event()
            monitor = None
            if sys.platform == "darwin":
                monitor = threading.Thread(target=_monitor_memory, args=(process, stopped), daemon=True)
                monitor.start()
            try:
                result, _ = process.communicate(data, timeout=18)
            except subprocess.TimeoutExpired as error:
                process.kill()
                process.communicate()
                raise ValueError("Processamento excedeu o limite de tempo.") from error
            finally:
                stopped.set()
                if monitor:
                    monitor.join(timeout=1.1)
    except OSError as error:
        raise ValueError("Isolamento do importador indisponível.") from error
    if process.returncode:
        raise ValueError("Arquivo rejeitado pelo processo isolado ou limite excedido.")
    response = json.loads(result)
    if "error" in response:
        raise ValueError(response["error"])
    for item in response["records"]:
        item["source"] = name
        if preview := item.get("preview"):
            item["preview"] = base64.b64decode(preview, validate=True)
    return response["records"]


if __name__ == "__main__":
    try:
        response = {"records": _worker(sys.argv[1])}
    except ValueError as error:
        message = str(error)
        response = {"error": message if message.endswith(".") and len(message) < 130
                    else "Arquivo inválido ou formato fora do escopo."}
    except Exception:
        response = {"error": "Arquivo inválido ou formato fora do escopo."}
    print(json.dumps(response, ensure_ascii=False))
