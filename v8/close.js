'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const fixed = [...document.querySelectorAll('[data-en]')].map(node => [node,node.textContent]);
  let lang='pt', view='intro', s;
  const t=(pt,en)=>lang==='pt'?pt:en;
  const names=()=>({ops:t('Operações','Operations'),treasury:t('Tesouraria','Treasury'),controller:'Controller'});
  const company=()=>s.org==='bank'?t('Investidor institucional','Institutional investor'):'Family office';
  function fresh(org) {
    return {org, role:'ops', phase:0, posted:[], checkpoint:[], replays:0, inspected:false,
      excluded:false, missing:false, conflict:false, attested:false, closed:false, decision:null,
      raw:Value8.defaults(org), log:[]};
  }
  const payments = [
    {id:'AU-P1',date:'2026-03-19',quarter:1,amount:30,row:2,receipt:'RC-301'},
    {id:'AU-P2',date:'2026-04-07',quarter:2,amount:50,row:3,receipt:'RC-502'}
  ];
  const duplicate = {id:'COPY-P1',date:'2026-04-07',quarter:2,amount:30,row:4,receipt:'RC-301'};
  const sheet=()=>s.org==='bank'?'ERP-Aurora.csv':'Aurora.csv';
  function ledger(){
    const hasSecond=s.phase===4;
    const snapshot=s.phase===2?s.checkpoint:s.posted;
    const verified=snapshot.filter(p=>!(s.missing && p.id==='AU-P2'));
    const paid=verified.reduce((sum,p)=>sum+p.amount,0);
    const first=verified.filter(p=>p.quarter===1).reduce((sum,p)=>sum+p.amount,0);
    const q1=first?100+first-20+5-3:null;
    const q2=hasSecond?q1+paid-first-12+1:null;
    const candidate=hasSecond&&!s.excluded?duplicate.amount:0;
    return {paid,pending:80-paid,eur:s.org==='bank'?62:22,q1,q2,
      delta:q2===null?null:151-q2,projected:q2===null?null:q2+candidate,
      suspectedDuplicate:candidate,verified:verified.length,expectedPayments:2,
      replayCount:s.replays,receiptMissing:s.missing,conflict:s.conflict};
  }
  function ready(){
    const l=ledger();
    return s.phase===4 && s.excluded && s.replays>0 && !s.conflict && !s.missing &&
      l.q1===112 && l.q2===151 && l.paid===80 && l.verified===2;
  }
  function revoke(){s.attested=false;s.closed=false;s.decision=null}
  function record(action,extra={}){
    const l=ledger();
    s.log.push({sequence:s.log.length+1,role:s.role,action,paid:l.paid,pending:l.pending,...extra});
  }
  function post(p){
    const prior=s.posted.find(r=>r.id===p.id);
    if(prior) return prior.amount===p.amount && prior.receipt===p.receipt?'repeated':'conflict';
    s.posted.push({...p});
    return 'posted';
  }
  function act(id){
    const byRole={attest:'treasury',close:'controller'};
    if(s.role!==(byRole[id]||'ops')) return;
    let message='';
    s.decision=null;
    if(id==='process' && s.phase===0){
      post(payments[0]);s.phase=1;record('first-payment');
      message=t('USD 30 registrados. Faltam USD 50.','USD 30 recorded. USD 50 remains.');
    } else if(id==='interrupt' && s.phase===1){
      s.checkpoint=s.posted.map(p=>({...p}));s.posted=[];s.phase=2;record('interrupted',{queued:'AU-P2'});
      message=t('Lote interrompido após AU-P1. AU-P2 está na fila.','Paused after AU-P1. AU-P2 is queued.');
    } else if(id==='restore' && s.phase===2){
      s.posted=s.checkpoint.map(p=>({...p}));s.phase=3;record('restored',{ids:s.posted.map(p=>p.id)});
      message=t('Ponto restaurado. O pagamento de USD 30 foi preservado.','Checkpoint restored. The USD 30 payment was preserved.');
    } else if(id==='send' && s.phase===3){
      post(payments[1]);s.phase=4;record('second-delivery',{id:'AU-P2',added:1});
      message=t('Segunda linha recebida. Confira a origem da cópia de USD 30.','Second row received. Check the source of the USD 30 copy.');
    } else if(id==='replay' && s.phase===4){
      if(post(payments[1])!=='repeated') return;
      s.replays++;record('replay',{id:'AU-P2',added:0});
      message=t('AU-P2 já existe. Nenhum lançamento novo.','AU-P2 already exists. No new posting.');
    } else if(id==='conflict' && s.phase===4&&!s.conflict){
      if(post({...payments[1],amount:51})!=='conflict')return;
      revoke();s.conflict=true;record('rejected',{id:'AU-P2',attempted:51,added:0});
      message=t('Conflito em AU-P2. USD 51 recusados. Revisões suspensas.','Conflict on AU-P2. USD 51 rejected. Reviews suspended.');
    } else if(id==='resolve'&&s.conflict){
      s.conflict=false;s.replays=0;record('original-selected',{id:'AU-P2',amount:50});
      message=t('Original de USD 50 selecionado. Teste o reenvio.','Original USD 50 selected. Test redelivery.');
    } else if(id==='inspect' && s.phase===4&&!s.excluded){
      s.inspected=true;$('source').open=true;record('compared',{rows:[2,4],receipt:'RC-301'});
      message=t('Linhas 2 e 4 usam o mesmo comprovante RC-301.','Rows 2 and 4 share receipt RC-301.');
    } else if(id==='exclude'&&s.inspected&&!s.excluded){
      const before=ledger().projected;
      s.excluded=true;record('exclude-copy',{id:duplicate.id,reason:'same-receipt-as-AU-P1',before,after:ledger().projected});
      message=t('Cópia excluída do cálculo. A linha original permanece na trilha.','Copy excluded. The original row remains in the audit trail.');
    } else if(id==='recover-proof'&&s.missing){
      s.missing=false;revoke();record('receipt-recovered',{id:'AU-P2',receipt:'RC-502'});
      message=t('Comprovante RC-502 recuperado no exemplo.','Sample receipt RC-502 recovered.');
    } else if(id==='attest'&&ready()&&!s.attested){
      s.attested=true;record('treasury-verified');message=t('Tesouraria conferiu as duas parcelas.','Treasury verified both payments.');
    } else if(id==='close'&&ready()&&s.attested&&!s.closed){
      s.closed=true;record('controller-approved');message=t('Fechamento aprovado na simulação.','Simulated close approved.');
    } else return;
    paint();
    const target=(id==='replay'&&s.replays===1&&$('to-treasury'))||$(id)||$('actions').querySelector('button:not(:disabled)')||$('next');
    target.focus({preventScroll:true});
    if(target.getBoundingClientRect().bottom>innerHeight || target.getBoundingClientRect().top<0)
      target.scrollIntoView({block:'center'});
    announce(message);
  }
  function announce(text){$('notice').textContent=text}
  function row(parent,key,value,flag=false){
    const el=document.createElement('div');
    el.className=flag?'row flag':'row';
    const name=document.createElement('strong'), detail=document.createElement('span');
    name.textContent=key;detail.textContent=value;
    el.append(name,detail);$(parent).append(el);
  }
  function sources(){
    return [...payments,duplicate].map(p=>({...p,source:sheet(),currency:'USD',ref:'AU-C1',
      receipt:s.missing&&p.id==='AU-P2'?null:p.receipt,
      status:p===duplicate?(s.phase<4?'not-received':s.excluded?'excluded':'quarantined'):
        !(s.phase===2?s.checkpoint:s.posted).some(r=>r.id===p.id)?'queued':s.missing&&p.id==='AU-P2'?'unverified':'verified'}));
  }
  function lines(){
    const l=ledger();
    $('call').textContent=t('Aviso AU-C1 · USD 80 com vencimento em 31/03/2026. Só pagamentos comprovados entram no caixa.',
      'Notice AU-C1 · USD 80 due March 31, 2026. Only verified payments count as cash.');
    $('one').classList.toggle('filled',l.verified>=1);
    $('two').classList.toggle('filled',l.verified===2);
    $('paid').textContent=t('Pago','Paid')+' · USD '+l.paid+' / 80';
    $('due').textContent=t('Pendente','Pending')+' · USD '+l.pending;
    for(const id of ['lines','sheet-data','balances','events']) $(id).replaceChildren();
    const states={'verified':t('Confirmado','Verified'),'queued':t('Na fila','Queued'),
      'unverified':t('Sem comprovante','No receipt'),'quarantined':t('Em análise','Under review'),
      'excluded':t('Cópia excluída','Copy excluded')};
    for(const p of sources()){
      if(p.status==='not-received')continue;
      row('lines',p.id+' · '+t('T','Q')+p.quarter,'USD '+p.amount+' · '+states[p.status],['unverified','quarantined'].includes(p.status));
      row('sheet-data',p.source+' · '+t('linha ','row ')+p.row,
        p.date+' · '+p.id+' · USD '+p.amount+' · '+(p.receipt||states.unverified));
    }
    row('sheet-data',t('Aviso e extratos','Notice and statements'), 'AU-C1 · AU-Q1 · AU-Q2 · AU-EUR-Q1');
    row('sheet-data',t('Fonte fictícia','Synthetic source'),t('Planilha de conferência do Fundo Aurora, investidor A. A cópia é um teste adicional da v8.','Review sheet for Aurora Fund, investor A. The copy is an extra v8 test.'));
    row('balances','AU-Q1 · USD 112',l.q1===null?t('Aguardando','Waiting'):'100 + 30 − 20 + 5 − 3 = '+l.q1);
    row('balances','AU-Q2 · USD 151',l.q2===null?t('Aguardando','Waiting'):'112 + '+(l.paid-30)+' − 12 + 1 = '+l.q2,l.delta!==null&&l.delta!==0);
    row('balances','AU-EUR-Q1 · EUR '+l.eur,(l.eur-2)+' + 2 = '+l.eur);
    row('balances',t('Fórmula USD','USD formula'),t('Abertura + aportes − distribuições + ganhos ou ajustes − taxas. EUR fica separado.','Opening + payments − distributions + gains or adjustments − fees. EUR stays separate.'));
    if(l.q2!==null){
      row('balances',t('Divergência projetada com cópia','Projected discrepancy with copy'),
        'USD '+(151-l.q2-30)+' · 151 − '+(l.q2+30),!s.excluded);
      row('balances',t('Diferença em USD no T2','Q2 difference in USD'),t('Extrato − cálculo','Statement − calculated')+' = '+l.delta,!!l.delta);
      row('balances',t('Se contar a cópia','Including the copy'),t('USD ','USD ')+(l.q2+30)+' → '+(s.excluded?t('após exclusão','after exclusion'):t('sem cópia','without copy'))+' USD '+l.q2,!s.excluded);
    }
    const words={'first-payment':['Primeira parcela','First payment'],interrupted:['Interrupção','Paused'],restored:['Restauração','Restored'],
      'second-delivery':['Segunda linha','Second delivery'],replay:['Reenvio · 0 novos','Replay · 0 new'],compared:['Fontes comparadas','Sources compared'],
      'exclude-copy':['Exclusão por RC-301 repetido','Duplicate RC-301 excluded'],rejected:['USD 51 recusados','USD 51 rejected'],
      'original-selected':['Original selecionado','Original selected'],'receipt-recovered':['Comprovante recuperado','Receipt recovered'],
      'missing-proof':['Sem comprovante','Missing receipt'],'treasury-verified':['Conferência','Verified'],'controller-approved':['Fechamento','Approved'],
      expand:['Expandir','Expand'],correct:['Corrigir','Correct'],stop:['Interromper','Stop'],'decision-cleared':['Premissas alteradas','Assumptions changed']};
    for(const event of s.log){
      const item=document.createElement('li');
      item.textContent=names()[event.role]+' · '+t(...words[event.action])+' · USD '+event.paid;
      $('events').append(item);
    }
    $('audit').querySelector('summary').textContent=t('Histórico de ações','Activity log')+' ('+s.log.length+')';
  }
  function panel(){
    const box=$('actions'), l=ledger();
    box.replaceChildren();
    function button(id,label,handler,secondary=false,disabled=false){
      const b=document.createElement('button');b.id=id;b.textContent=label;b.disabled=disabled;
      b.className=secondary?'quiet':'primary';b.onclick=handler||(()=>act(id));box.append(b);
    }
    function transfer(role){
      button('to-'+role,t('Assumir papel de ','Switch to ')+names()[role],()=>{
        changeRole(role);$('actions').querySelector('button:not(:disabled)')?.focus();
      });
    }
    function info(a,b){$('next').textContent=a;$('explain').textContent=b}
    $('stage').textContent=names()[s.role]+' · '+l.verified+'/2 '+t('comprovantes','receipts');
    $('review').textContent=t('Reenvios sem duplicação','Duplicate-free replays')+' · '+s.replays+' / '+t('mín. 1','min. 1')+
      ' · '+t('Revisões','Reviews')+' '+(Number(s.attested)+Number(s.closed))+'/2';
    $('missing').checked=s.missing;
    $('missing').disabled=s.role!=='ops';
    if(s.role!=='ops'&&!ready()){
      info(t('Revisão bloqueada','Review blocked'),s.missing?t('Falta o comprovante de USD 50. Volte a Operações.','The USD 50 receipt is missing. Return to Operations.'):
      t('Operações precisa concluir a recuperação, resolver as exceções e testar o reenvio.','Operations must recover the batch, resolve exceptions and replay the payment.'));
      button(s.role==='treasury'?'attest':'close',s.role==='treasury'?t('Atestar parcelas','Verify payments'):t('Aprovar fechamento','Approve close'),null,false,true);
      transfer('ops');return;
    }
    if(s.role==='treasury'){
      info(t('Conferir comprovantes','Check receipts'),t('Compare RC-301 e RC-502 com as linhas 2 e 3. Confirme USD 30 + 50, sem a cópia.','Compare RC-301 and RC-502 against rows 2 and 3. Confirm USD 30 + 50 without the copy.'));
      if(!s.attested)button('attest',t('Atestar parcelas','Verify payments'));
      else transfer('controller');
    } else if(s.role==='controller'){
      if(!s.attested){
        info(t('Falta a conferência','Verification needed'),t('A tesouraria deve verificar os dois comprovantes antes do fechamento.','Treasury must verify both receipts before closing.'));
        button('close',t('Aprovar fechamento','Approve close'),null,false,true);transfer('treasury');
      } else if(!s.closed){
        info(t('Aprovar o fechamento?','Approve the close?'),t('USD 112 no T1 e USD 151 no T2. A diferença é zero. A conta EUR ','USD 112 in Q1 and USD 151 in Q2. The difference is zero. The EUR account of ')+l.eur+t(' continua separada.',' remains separate.'));
        button('close',t('Aprovar fechamento','Approve close'));
      } else {
        info(t('Fechamento aprovado','Close approved'),t('Agora compare os custos e decida se o ensaio deve continuar.','Now compare costs and decide whether the exercise should continue.'));
        button('evaluate',t('Avaliar viabilidade','Review business case'),()=>go('business'));
      }
    } else if(s.phase<4){
      const steps=[
        ['process',t('Conferir o primeiro trimestre','Check the first quarter'),t('O aviso não é caixa. Processe apenas os USD 30 recebidos em março.','A notice is not cash. Process only the USD 30 received in March.'),t('Processar USD 30','Process USD 30')],
        ['interrupt',t('Simular uma falha','Simulate an interruption'),t('O primeiro trimestre fechou em USD 112. Interrompa a entrega antes de lançar abril.','The first quarter closed at USD 112. Interrupt the delivery before posting April.'),t('Interromper lote','Interrupt batch')],
        ['restore',t('Lote interrompido','Batch interrupted'),t('A última linha confirmada foi AU-P1. Em 1º de abril, USD 50 continuavam pendentes. Restaure a cópia em memória.','AU-P1 was last confirmed. USD 50 remained open on April 1. Restore the in-memory checkpoint.'),t('Restaurar ponto salvo','Restore checkpoint')],
        ['send',t('Retomar o segundo trimestre','Resume the second quarter'),t('Uma parcela recuperada. Entregue AU-P2 de 7 de abril e confira a planilha.','One payment recovered. Deliver AU-P2 from April 7 and check the sheet.'),t('Enviar USD 50','Send USD 50')]];
      const [id,a,b,c]=steps[s.phase];info(a,b);button(id,c);
    } else {
      if(s.conflict){
        info(t('ID com valor divergente','Conflicting amount'),t('O mesmo AU-P2 chegou com USD 51. Recusamos a alteração. Confira USD 50 na linha 3.','AU-P2 arrived again for USD 51. The change was rejected. Check USD 50 on row 3.'));
        button('resolve',t('Manter original de USD 50','Keep USD 50 original'));return;
      }
      if(s.missing){
        info(t('Falta o comprovante','Receipt missing'),t('AU-P2 aguarda RC-502. Os USD 50 não entram no saldo confirmado.','AU-P2 awaits RC-502. USD 50 is excluded from verified cash.'));
        button('recover-proof',t('Recuperar comprovante','Recover receipt'));
      } else if(!s.excluded){
        info(s.inspected?t('Mesmo comprovante','Same receipt'):t('Há uma cópia de USD 30','A USD 30 copy appeared'),
          s.inspected?t('RC-301 já liquidou AU-P1 em março. A linha 4 de abril aponta para o mesmo recibo. Excluir a cópia mantém a fonte e o valor original.','RC-301 settled AU-P1 in March. Row 4 in April points to the same receipt. Excluding the copy keeps the source and original amount.'):
          t('Se a linha 4 entrar no cálculo, o saldo sobe a USD 181. O extrato informa USD 151. Compare os comprovantes antes de excluir.','Counting row 4 would raise the balance to USD 181. The statement says USD 151. Compare receipts before excluding it.'));
        if(!s.inspected)button('inspect',t('Comparar linhas 2 e 4','Compare rows 2 and 4'));
        else button('exclude',t('Excluir cópia por recibo repetido','Exclude duplicate receipt'));
      } else if(!s.replays){
        info(t('Testar o reenvio','Test redelivery'),t('Reenvie AU-P2. A chave já registrada deve impedir outro lançamento.','Send AU-P2 again. Its recorded ID should prevent another posting.'));
      } else {
        info(t('Duas parcelas, USD 80','Two payments, USD 80'),t('O reenvio adicionou zero. Encaminhe as duas fontes para conferência.','Replay added zero. Pass both sources to Treasury.'));
        transfer(s.attested?'controller':'treasury');
      }
      button('replay',t('Reenviar AU-P2','Replay AU-P2'),null,s.missing||!s.excluded||!!s.replays);
      button('conflict',t('Testar conflito de USD 51','Test USD 51 conflict'),null,true);
    }
  }
  function canExpand(e){
    return ready()&&s.attested&&s.closed&&e.valid&&e.canExpand&&s.role==='controller';
  }
  function verdict(){
    const e=Value8.calc(s.org,s.raw), controller=s.role==='controller';
    $('gate').textContent=!e.valid?t('Revise os campos indicados.','Check the marked fields.'):
      !controller?t('Assuma o papel de controller para registrar sua decisão.','Switch to Controller to record a decision.'):
      !ready()||!s.closed?t('Expansão bloqueada. Resolva as pendências e obtenha as duas revisões no fechamento.','Expansion blocked. Resolve pending items and complete both reviews in Close.'):
      !e.canExpand?t('Expansão bloqueada pelas premissas econômicas. Revise os custos e a perda conservadora.','Expansion blocked by the economics. Review costs and the conservative downside.'):
      t('Requisitos atendidos. A decisão vale apenas para o próximo ensaio fictício.','Checks passed. The decision applies only to another fictional exercise.');
    $('expand').disabled=!canExpand(e);
    $('stop').disabled=$('correct').disabled=!controller||!e.valid;
    $('export').disabled=!controller||!e.valid||!s.decision;
    for(const d of ['expand','correct','stop']) $(d).setAttribute('aria-pressed',String(s.decision===d));
    $('effect').textContent=s.decision===null?'':{
      expand:t('Expandir · repetir com outro lote fictício, sem ativar produção.','Expand · repeat with another synthetic batch. No live rollout.'),
      correct:t('Corrigir · revisar as exceções e premissas. Repetir o ensaio antes de avançar.','Correct · review exceptions and assumptions. Repeat the exercise before proceeding.'),
      stop:t('Interromper · suspender o ensaio e voltar à planilha de controle.','Stop · suspend the exercise and return to the control sheet.')
    }[s.decision];
  }
  function paint(){
    document.documentElement.lang=lang==='pt'?'pt-BR':'en';
    for(const [n,pt] of fixed)n.textContent=t(pt,n.dataset.en);
    for(const code of ['pt','en']) $(code).setAttribute('aria-pressed',String(lang===code));
    for(const [id,page] of [['home','intro'],['work','case'],['costs','business']]){
      $(id).setAttribute('aria-current',page===view?'page':'false');
    }
    $('intro').hidden=view!=='intro'; $('desk').hidden=view==='intro';
    $('case').hidden=view!=='case';$('business').hidden=view!=='business';
    $('switch').hidden=!s;$('starts').hidden=!!s;$('resume').hidden=!s;
    $('home-note').textContent=s?company()+t(' · em andamento. Reinicie para trocar.',' · in progress. Restart to switch.'):
      t('Exemplos locais · Sem cadastro. Fechamento abre o caso institucional.','Local samples · No sign-in. Close opens the institutional case.');
    if(!s)return;
    $('customer').textContent=company()+' · Aurora / A';
    $('role').value=s.role;
    $('title').textContent=view==='business'?t('Vale a pena continuar?','Should we continue?'):t('Fechamento de junho','June close');
    if(view==='case'){lines();panel()}
    if(view==='business'){
      Value8.render($('economy'),s.org,lang,s.raw,()=>{
        if(s.decision)record('decision-cleared');
        s.decision=null;announce('');verdict();
      });
      verdict();
    }
  }
  function go(page){
    if(!s&&page!=='intro')s=fresh('bank');
    view=page;announce('');paint();
    $('main').focus({preventScroll:true});window.scrollTo(0,0);
  }
  function changeRole(role){
    s.role=role;paint();announce(t('Papel simulado · ','Simulated role · ')+names()[role]);
  }
  $('role').onchange=()=>changeRole($('role').value);
  $('missing').onchange=()=>{
    if(s.role!=='ops')return;
    s.missing=$('missing').checked;revoke();record(s.missing?'missing-proof':'receipt-recovered',{id:'AU-P2'});
    paint();announce(s.missing?t('Sem RC-502. Fechamento bloqueado.','Missing RC-502. Close blocked.'):
      t('Comprovante restabelecido. Repita as revisões.','Receipt restored. Repeat the reviews.'));
  };
  for(const langCode of ['pt','en']) $(langCode).onclick=()=>{lang=langCode;announce('');paint()};
  for(const org of ['bank','office']) $('start-'+org).onclick=()=>{s=fresh(org);go('case')};
  $('home').onclick=()=>go('intro');
  $('work').onclick=$('back').onclick=$('resume').onclick=()=>go('case');
  $('costs').onclick=()=>go('business');
  $('switch').onclick=$('reset').onclick=()=>{
    s=null;
    Value8.dispose($('economy'));
    for(const id of ['events','actions','lines','balances','sheet-data','economy','effect','gate','customer','next','explain','paid','due','stage','review'])$(id).replaceChildren();
    $('role').value='ops';$('missing').checked=false;
    document.querySelectorAll('details').forEach(d=>{d.open=d.id==='options'});
    go('intro');announce(t('Simulação reiniciada. Escolha um exemplo.','Simulation reset. Choose an example.'));
  };
  for(const choice of ['expand','correct','stop'])$(choice).onclick=()=>{
    const e=Value8.calc(s.org,s.raw);
    if(!e.valid||s.role!=='controller'||(choice==='expand'&&!canExpand(e)))return;
    s.decision=choice;record(choice);verdict();
  };
  $('export').onclick=()=>{
    const economics=Value8.calc(s.org,s.raw);
    if(!s.decision||!economics.valid||s.role!=='controller'||(s.decision==='expand'&&!canExpand(economics)))return;
    const packet={version:'8.0',synthetic:true,periods:['2026-Q1','2026-Q2'],stage:['start','partial','interrupted','restored','delivered'][s.phase],
      units:{money:'BRL',horizonMonths:12,adoption:'%',conversion:'%',roi:'ratio',minutes:'per item',volume:'items/month'},calculation:'browser',org:s.org,client:company(),fund:'Aurora',investor:'A',
      language:lang,decision:s.decision,effect:$('effect').textContent,eligibility:$('gate').textContent,
      ledger:ledger(),notice:{id:'AU-C1',amount:80,currency:'USD',due:'2026-03-31'},
      statements:[{id:'AU-Q1',ccy:'USD',closing:112},{id:'AU-Q2',ccy:'USD',closing:151},{id:'AU-EUR-Q1',ccy:'EUR',closing:ledger().eur}],
      sources:sources(),history:s.log,review:{treasury:s.attested,controller:s.closed},economics,
      assumptions:economics.assumptions,
      limits:t('Simulação local. Papéis, comprovantes e benefícios fictícios. Sem autorização ou recuperação real.','Browser simulation. Fictional roles, receipts and benefits. No real authorization or system recovery.')};
    const url=URL.createObjectURL(new Blob([JSON.stringify(packet,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='fund-8-'+s.org+'.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
    announce(t('Resumo JSON gerado localmente.','JSON summary created locally.'));
  };
  addEventListener('pageshow',event=>{if(event.persisted)$('reset').click()});
  paint();
})();
