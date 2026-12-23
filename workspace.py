"""Streamlit workbench for one local analyst using synthetic data."""
from contextlib import closing
import json
import sqlite3
import time

import assistant_local
import exports
import ledger
import repository as repo
from pathlib import Path

import streamlit as st

import demo_files

BASE = Path(__file__).resolve().parent
COMMON = ('id', 'fund', 'investor', 'period', 'currency', 'date')
FIELDS = {
    'statement': ('opening', 'closing', 'adjustments', 'fees', 'expenses', 'gains', 'losses',
                  'commitment', 'prior_called', 'expected_ids'),
    'call': ('amount',), 'settlement': ('amount', 'ref'), 'distribution': ('amount',)
}
TEXT = dict(id='ID|ID', kind='Tipo|Type', fund='Fundo|Fund', investor='Investidor|Investor',
            period='Período|Quarter', currency='Moeda|Currency', date='Data|Date', amount='Valor|Amount',
            ref='ID da chamada|Call ID', opening='Abertura|Opening', closing='Fechamento|Closing',
            adjustments='Ajustes|Adjustments', fees='Taxas|Fees', expenses='Despesas|Expenses',
            gains='Ganhos|Gains', losses='Perdas|Losses', commitment='Compromisso|Commitment',
            prior_called='Chamado anterior|Previously called', expected_ids='IDs esperados|Expected IDs',
            statement='Extrato|Statement', call='Chamada|Call', distribution='Distribuição|Distribution',
            settlement='Liquidação|Settlement', high='alta|high', medium='média|medium', low='baixa|low')


def tr(pt, en):
    return en if st.session_state.get('locale') == 'EN' else pt


def label(key):
    return tr(*TEXT[key].split('|')) if key in TEXT else key


def editor(record, prefix):
    kinds = ['', *FIELDS]
    kind = st.selectbox(label('kind'), kinds, index=kinds.index(record.get('kind'))
                        if record.get('kind') in kinds else 0, format_func=label, key=prefix+'kind')
    updated = {'kind': kind}
    cols = st.columns(2)
    for i, key in enumerate((*COMMON, *FIELDS.get(kind, ()))):
        rating = record.get('confidence', {}).get(key)
        title = label(key) + (' · ' + label(str(rating)) if rating else '')
        updated[key] = cols[i%2].text_input(title, value=record.get(key, ''), max_chars=350,
                                            key=prefix+key, disabled=key=='id' and prefix.startswith('edit:'))
    return {k:v.strip() for k,v in updated.items() if v.strip()}


def evidence(record):
    st.subheader(tr('Origem', 'Source'))
    st.text(f"{record.get('source','')} · {tr('página / linha','page / row')} {record.get('page','')}")
    if record.get('preview'):
        st.image(record['preview'], width='stretch')
    st.code(record.get('text',''), language=None, wrap_lines=True)


def read_batch(items):
    from ingestion import ingest
    if not 1 <= len(items) <= 8 or sum(len(data) for _,data in items) > 12_000_000:
        raise ValueError('batch')
    rows = []
    for name, data in items:
        rows.extend(ingest(name, data))
        if len(rows) > 100:
            raise ValueError('rows')
    if not rows:
        raise ValueError('empty')
    return rows


def upload(db, rev):
    st.header(tr('Ler documentos', 'Read documents'))
    st.write(tr('Use apenas dados fictícios. Descompacte o kit antes de enviar os três arquivos.',
                'Synthetic data only. Unzip the kit before selecting the three files.'))
    st.caption(tr('Uso individual em macOS. O banco guarda trechos sem criptografia. O leitor bloqueia rede e mantém acesso parcial a arquivos locais. Linux não validado.',
                  'Single-user macOS demo. Excerpts are stored unencrypted. The reader blocks networking and retains partial filesystem access. Linux is unverified.'))
    st.download_button(tr('Baixar kit fictício', 'Download sample kit'), demo_files.kit(),
                       'aurora.zip', 'application/zip', on_click='ignore')
    items = st.file_uploader(tr('Até 8 arquivos · 12 MB e 100 registros por lote', 'Up to 8 files · 12 MB and 100 records per batch'),
                             type=['pdf','png','jpg','jpeg','csv','xlsx'], accept_multiple_files=True,
                             key='files'+str(st.session_state.get('reset',0)))
    a,b = st.columns(2)
    example = a.button(tr('Ler kit Aurora', 'Read Aurora kit'), type='primary')
    process = b.button(tr('Processar arquivos', 'Process files'), disabled=not items)
    if example or process:
        clear_drafts()
        with st.spinner(tr('Lendo páginas e tabelas…','Reading pages and tables…')):
            try:
                start = time.perf_counter()
                batch = list(demo_files.files().items()) if example else [(i.name,i.getvalue()) for i in items]
                st.session_state.drafts = read_batch(batch)
                st.session_state.batch_id = str(time.time_ns())
                repo.observe(db, 'ingest', 'ok', (time.perf_counter()-start)*1000)
            except (OSError, ValueError, RuntimeError):
                repo.observe(db, 'ingest', 'error', (time.perf_counter()-start)*1000)
                st.error(tr('Lote recusado. Confira tipo, limites, conteúdo e modelo local. Tente o kit.',
                            'Batch rejected. Check format, limits, content and local model. Try the kit.'))
    if st.session_state.get('drafts'):
        review_drafts(db, rev)


def clear_drafts():
    for key in ('drafts','batch_id','checked','pick_draft'):
        st.session_state.pop(key, None)
    st.session_state.reset = st.session_state.get('reset',0)+1


def review_drafts(db, rev):
    rows = st.session_state.drafts
    checked = st.session_state.setdefault('checked', {})
    st.divider()
    st.write(tr('Confirme cada registro. A confiança indica a qualidade da leitura e não é uma probabilidade.',
                'Confirm each record. Confidence indicates reading quality and is not a probability.'))
    ix = st.selectbox(tr('Registro','Record'), range(len(rows)), key='pick_draft',
                      format_func=lambda i:f"{i+1} · {rows[i].get('id','?')} · {rows[i]['source']}")
    record = rows[ix]
    left,right = st.columns(2)
    with left:
        evidence(record)
    with right:
        st.subheader(tr('Conferência humana','Human review'))
        with st.expander(tr('Comparar sugestões locais', 'Compare local suggestions')):
            st.caption(tr('Compare rótulos e transcreva apenas o que conferir na origem.',
                          'Compare labels. Enter only what you can verify in the source.'))
            if st.button(tr('Comparar modelos', 'Compare models')):
                for method in ('rules','bayes','nearest'):
                    start = time.perf_counter()
                    proposal = assistant_local.extract(record['text'],method)
                    elapsed = (time.perf_counter()-start)*1000
                    repo.observe(db,method,'suggested' if proposal else 'abstain',elapsed)
                    st.text(f'{method} · {elapsed:.1f} ms')
                    st.json(proposal)
        current = editor({**record, **checked.get(ix,{})}, st.session_state.batch_id+':'+str(ix)+':')
        if st.button(tr('Confirmar campos','Confirm fields'),type='primary'):
            if not all(k in current for k in (*COMMON,'kind')):
                st.error(tr('Preencha a identificação.','Complete identification.'))
            else:
                try:
                    ledger.validate(current)
                    checked[ix] = current
                    st.success(tr('Campos conferidos.', 'Fields reviewed.'))
                except ValueError:
                    st.error(tr('Confira IDs, trimestre, data ISO e valores com duas casas e ponto.',
                                'Check IDs, quarter, ISO date and amounts with two decimal places.'))
        if ix in checked and checked[ix] != current:
            del checked[ix]
    st.write(tr('Conferidos','Reviewed'), len(checked), '/', len(rows))
    if st.button(tr('Gravar e conciliar', 'Save and reconcile'), disabled=len(checked)!=len(rows)):
        batch = [{**checked[i], **{k:r[k] for k in ('page','source','text')},
                  'confidence':{k:v for k,v in r['confidence'].items() if k in checked[i] and checked[i][k]==r.get(k)}}
                 for i,r in enumerate(rows)]
        repo.add_batch(db,batch,rev)
        clear_drafts()
        saved()
    if st.button(tr('Descartar rascunhos','Discard drafts')):
        clear_drafts()
        st.rerun()


def show():
    st.html("""<style>.stMainBlockContainer{max-width:1180px;padding:1rem 5% 4rem}
    h1,h2,h3{font-family:"Arial Rounded MT Bold","Avenir Next",sans-serif}
    .stButton button,.stDownloadButton button{min-height:44px;border-radius:32px}
    </style>""")
    logo,title,language = st.columns([1,6,2])
    logo.image(str(BASE/'web/assets/mark.svg'), width=62)
    title.title('Fund Intelligence AI')
    language.radio('Idioma / Language', ['PT','EN'],horizontal=True,key='locale')
    st.caption(tr('Somente exemplos fictícios. As confirmações ficam no SQLite deste computador. As prévias são temporárias.',
                  'Fictional examples only. Confirmed records stay in SQLite on this computer. Previews are temporary.'))
    if st.session_state.pop('saved',False):
        st.success(tr('Alteração salva. Consulte a fila e o histórico.', 'Saved. See the queue and history.'))
    with closing(repo.local_db()) as db:
        rev = repo.revision(db)
        choices = [('Fila','Queue'),('Importar','Import'),('Registros','Records'),
                   ('Cadastro','Registry'),('Histórico','History')]
        section = st.radio(tr('Área','Area'),list(range(5)),horizontal=True,
                           format_func=[tr(*pair) for pair in choices].__getitem__, key='area')
        try:
            [queue,upload,corrections,registry,history][section](db,rev)
        except (ValueError,sqlite3.Error):
            st.error(tr('Não foi possível gravar. Confira IDs repetidos, formatos, lote e versão. Reabra a área antes de tentar de novo.',
                        'Save failed. Check duplicate IDs, formats, batch and revision. Reopen the area before retrying.'))
    st.image(str(BASE/'web/assets/fund-ribbon.svg'),width=195)
    st.caption(tr('Maria Beatriz Paschoal · Dados sintéticos · Processamento local',
                  'Maria Beatriz Paschoal · Synthetic data · Local processing'))


def saved():
    st.session_state.saved = True
    st.rerun()


def registry(db, rev):
    st.header(tr('Fundos e investidores','Funds and investors'))
    st.caption(tr('O lote também cadastra os pares confirmados.', 'Confirmed batches also register account pairs.'))
    with st.form('pair'):
        fund = st.text_input(label('fund'),max_chars=120)
        investor = st.text_input(label('investor'),max_chars=120)
        if st.form_submit_button(tr('Cadastrar par','Register pair')):
            repo.register(db,fund,investor,rev)
            saved()
    for row in db.execute('SELECT * FROM registry ORDER BY fund,investor'):
        st.text('  /  '.join(row))


def corrections(db,rev):
    st.header(tr('Corrigir um registro','Correct a record'))
    records = repo.records(db,False)
    if not records:
        st.info(tr('Carregue a amostra na fila.', 'Load the sample in the queue.'))
        return
    by_id = {r['id']:r for r in records}
    identifier = st.selectbox('ID',list(by_id))
    record = by_id[identifier]
    active = db.execute('SELECT active FROM records WHERE id=?',(identifier,)).fetchone()[0]
    a,b = st.columns(2)
    with a:
        evidence(record)
        st.write(tr('O ID e a origem são preservados. Alterações reabrem as decisões para nova revisão.',
                    'ID and source are preserved. Changes reopen decisions for review.'))
    with b:
        prefix = f'edit:{rev}:{identifier}:'
        updated = editor(record,prefix)
        enabled = st.checkbox(tr('Incluir no cálculo','Include in calculation'),bool(active),key=prefix+'active')
        if st.button(tr('Salvar e recalcular','Save and recalculate'),type='primary',key=prefix+'save'):
            repo.amend(db,identifier,updated,rev,enabled)
            saved()


def history(db,rev):
    st.header(tr('Histórico de decisões', 'Decision history'))
    st.caption(tr('Últimos 100 eventos em UTC. O registro é local e não é inviolável.',
                  'Last 100 events in UTC. The local log is not tamper-proof.'))
    st.dataframe([dict(r) for r in db.execute('SELECT * FROM events ORDER BY seq DESC LIMIT 100')],
                 hide_index=True,width='stretch')
    st.subheader(tr('Leituras, erros e abstenções','Reads, errors and abstentions'))
    st.caption(tr('Até 1.000 execuções locais. Perguntas e arquivos brutos ficam fora das métricas.',
                  'Up to 1,000 local runs. Metrics exclude questions and raw documents.'))
    st.dataframe([dict(r) for r in db.execute('''SELECT task, outcome, count(*) AS n,
                  round(avg(elapsed_ms),2) AS avg_ms FROM observations GROUP BY task,outcome''')],
                 hide_index=True,width='stretch')


def queue(db,rev):
    st.header(tr('Fila de revisão','Review queue'))
    st.write(tr('Carregue o exemplo para conferir uma chamada parcial e uma possível duplicata. Ou use Importar.',
                'Load the sample to check a partial call and a possible duplicate. Or choose Import.'))
    if st.button(tr('Carregar carteiras fictícias','Load synthetic portfolios'),disabled=bool(
            db.execute("SELECT 1 FROM records WHERE id='AU-Q1'").fetchone())):
        repo.add_batch(db,ledger.synthetic(),rev)
        saved()
    accounts = ledger.reconcile(repo.records(db))
    if not accounts:
        st.info(tr('Nenhum registro ativo.', 'No active records.'))
        return
    decisions = dict(db.execute('SELECT scope,state FROM decisions'))
    states = {'open':tr('Aberto','Open'),'approved':tr('Aprovado','Approved'),
              'escalated':tr('Encaminhado','Escalated')}
    def state(r):
        return decisions.get(repo.scope(r),'open')
    if st.checkbox(tr('Somente alertas', 'Alerts only')):
        accounts = [r for r in accounts if r['alerts']]
    if not accounts:
        st.info(tr('Nenhuma divergência neste filtro.', 'No issues for this filter.'))
        return
    idx = st.selectbox(tr('Conta e período', 'Account and quarter'),range(len(accounts)),
                       format_func=lambda i:exports.heading(accounts[i])+' · '+states[state(accounts[i])])
    row = accounts[idx]
    key = repo.scope(row)
    en = st.session_state.locale=='EN'
    left,right = st.columns([1.15,1])
    with left:
        st.subheader(tr('Composição','Breakdown')+' · '+row['currency'])
        st.dataframe([{tr('Campo','Field'):labels[en], row['currency']:row[k] or '—'}
                      for k,labels in exports.METRICS.items()],hide_index=True,width='stretch',height=565)
        st.caption(tr('Traço indica valor desconhecido. O compromisso considera chamadas emitidas. O saldo considera pagamentos.',
                      'A dash means unknown. Commitment uses issued calls. Balance uses payments.'))
        st.subheader(tr('Documentos','Documents'))
        for source in row['sources']:
            with st.expander(source['id']+' · '+label(source['kind'])):
                st.text(f"{source.get('source','')} · {source.get('page','')}")
                st.code(source.get('text',''),language=None,wrap_lines=True)
                st.json({k:v for k,v in source.items() if k not in ('text','confidence')})
    with right:
        st.subheader(tr('Decisão humana','Human decision'))
        st.metric(tr('Diferença','Difference'),row['currency']+' '+(row['difference'] or '—'))
        for alert in row['alerts']:
            st.warning(ledger.LABELS[alert][en])
        if not row['alerts']:
            st.success(tr('Saldo conciliado. Confirme a documentação.', 'Matched. Check the evidence.'))
        permitted = ['open','escalated'] if row['alerts'] else list(states)
        choice = st.selectbox(tr('Decisão','Decision'),permitted,format_func=states.get,
                              index=permitted.index(state(row)),key=f'decision:{rev}:{key}')
        st.caption(tr('Encaminhar registra a decisão localmente. Nenhuma mensagem será enviada.',
                      'Escalation records a local decision. No message is sent.'))
        if st.button(tr('Registrar decisão','Record decision'),key=f'apply:{rev}:{key}',type='primary'):
            repo.decide(db,key,choice,rev)
            saved()
        st.subheader(tr('Perguntar às fontes','Ask the sources'))
        with st.form(f'q:{rev}:{key}'):
            question = st.text_input(tr('Pergunta sobre esta conta','Question about this account'),
                                     value=tr('Qual é o saldo final?','What is the closing balance?'),max_chars=400)
            if st.form_submit_button(tr('Consultar','Ask')):
                start = time.perf_counter()
                answer = assistant_local.ask(question,row,'en' if en else 'pt')
                repo.observe(db,'ask','abstain' if answer['abstain'] else 'answered',
                             (time.perf_counter()-start)*1000)
                st.text(answer['answer'])
                if answer['ids']:
                    st.text(tr('Fontes','Sources')+' · '+', '.join(answer['ids']))
        st.subheader(tr('Relatório da conta','Account report'))
        for fmt,data,mime in (
            ('Excel',exports.excel(row,en,state(row)),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
            ('PDF',exports.pdf(row,en,state(row)),'application/pdf'),
            ('JSON',json.dumps({'version':'6.0','synthetic':True,'decision':state(row),'row':row},
                               ensure_ascii=False,indent=2).encode(),'application/json')):
            ext = 'xlsx' if fmt=='Excel' else fmt.lower()
            st.download_button(fmt,data,'fund-6.'+ext,mime,on_click='ignore')
