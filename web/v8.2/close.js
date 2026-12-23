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
      message=t('Primeira parcela registrada. USD 50 seguem pendentes.','First payment recorded. USD 50 is still outstanding.');
    } else if(id==='interrupt' && s.phase===1){
      s.checkpoint=s.posted.map(p=>({...p}));s.posted=[];s.phase=2;record('interrupted',{queued:'AU-P2'});
      message=t('Lote interrompido após AU-P1. AU-P2 está na fila.','Batch interrupted after AU-P1. AU-P2 is queued.');
    } else if(id==='restore' && s.phase===2){
      s.posted=s.checkpoint.map(p=>({...p}));s.phase=3;record('restored',{ids:s.posted.map(p=>p.id)});
      message=t('Ponto restaurado. O pagamento de USD 30 foi preservado.','Checkpoint restored. The USD 30 payment was preserved.');
    } else if(id==='send' && s.phase===3){
      post(payments[1]);s.phase=4;record('second-delivery',{id:'AU-P2',added:1});
      message=t('AU-P2 recebido. Confira o comprovante e a cópia de USD 30.','AU-P2 received. Check its receipt and investigate the USD 30 duplicate.');
    } else if(id==='replay' && s.phase===4){
      if(post(payments[1])!=='repeated') return;
      s.replays++;record('replay',{id:'AU-P2',added:0});
      message=t('AU-P2 já existe. Nenhum lançamento novo.','AU-P2 already exists. No new posting.');
    } else if(id==='conflict' && s.phase===4&&!s.conflict){
      if(post({...payments[1],amount:51})!=='conflict')return;
      revoke();s.conflict=true;record('rejected',{id:'AU-P2',attempted:51,added:0});
      message=t('A versão de USD 51 de AU-P2 foi recusada. A revisão fica bloqueada até resolver o conflito.','The USD 51 version of AU-P2 was rejected. Review is blocked until the conflict is resolved.');
    } else if(id==='resolve'&&s.conflict){
      s.conflict=false;s.replays=0;record('original-selected',{id:'AU-P2',amount:50});
      message=t('Valor original de USD 50 mantido. Reenvie AU-P2 para testar se ele entra de novo.','The original USD 50 amount was kept. Resend AU-P2 to check for duplicate posting.');
    } else if(id==='inspect' && s.phase===4&&!s.excluded){
      s.inspected=true;$('source').open=true;record('compared',{rows:[2,4],receipt:'RC-301'});
      message=t('Linhas 2 e 4 usam o mesmo comprovante RC-301.','Rows 2 and 4 share receipt RC-301.');
    } else if(id==='exclude'&&s.inspected&&!s.excluded){
      const before=ledger().projected;
      s.excluded=true;record('exclude-copy',{id:duplicate.id,reason:'same-receipt-as-AU-P1',before,after:ledger().projected});
      message=t('Cópia excluída do cálculo. A linha original permanece na trilha.','Copy excluded. The original row remains in the audit trail.');
    } else if(id==='recover-proof'&&s.missing){
      s.missing=false;revoke();record('receipt-recovered',{id:'AU-P2',receipt:'RC-502'});
      message=t('Comprovante fictício RC-502 recuperado. Continue a conferência.','Sample receipt RC-502 recovered. Continue the review.');
    } else if(id==='attest'&&ready()&&!s.attested){
      s.attested=true;record('treasury-verified');message=t('Tesouraria conferiu as duas parcelas.','Treasury verified both payments.');
    } else if(id==='close'&&ready()&&s.attested&&!s.closed){
      s.closed=true;record('controller-approved');message=t('Fechamento do trimestre aprovado na simulação.','Quarter close approved in the simulation.');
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
    $('call').textContent=t('Aviso de chamada AU-C1 · USD 80 com vencimento em 31/03/2026. Só parcelas com comprovante entram no saldo confirmado.',
      'Capital call notice AU-C1 · USD 80 due March 31, 2026. The verified balance includes only payments backed by receipts.');
    $('one').classList.toggle('filled',l.verified>=1);
    $('two').classList.toggle('filled',l.verified===2);
    $('paid').textContent=t('Confirmado','Verified')+' · USD '+l.paid+' / 80';
    $('due').textContent=t('Pendente','Outstanding')+' · USD '+l.pending;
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
    row('sheet-data',t('Fonte fictícia','Synthetic source'),t('Planilha fictícia do Fundo Aurora, investidor A. A linha duplicada faz parte do teste.','Sample spreadsheet for Aurora Fund, investor A. The duplicate row is part of the exercise.'));
    row('balances','AU-Q1 · USD 112',l.q1===null?t('Aguardando','Waiting'):'100 + 30 − 20 + 5 − 3 = '+l.q1);
    row('balances','AU-Q2 · USD 151',l.q2===null?t('Aguardando','Waiting'):'112 + '+(l.paid-30)+' − 12 + 1 = '+l.q2,l.delta!==null&&l.delta!==0);
    row('balances','AU-EUR-Q1 · EUR '+l.eur,(l.eur-2)+' + 2 = '+l.eur);
    row('balances',t('Fórmula USD','USD formula'),t('Abertura + aportes − distribuições + ganhos ou ajustes − taxas. O saldo em EUR fica em uma conta separada.','Opening balance + contributions − distributions + gains or adjustments − fees. The EUR balance is tracked separately.'));
    if(l.q2!==null){
      row('balances',t('Divergência projetada com cópia','Projected discrepancy with copy'),
        'USD '+(151-l.q2-30)+' · 151 − '+(l.q2+30),!s.excluded);
      row('balances',t('Diferença em USD no T2','Q2 difference in USD'),t('Extrato − valor calculado','Statement balance − calculated balance')+' = '+l.delta,!!l.delta);
      row('balances',t('Se contar a cópia','Including the copy'),t('USD ','USD ')+(l.q2+30)+' → '+(s.excluded?t('após exclusão','after exclusion'):t('sem cópia','without copy'))+' USD '+l.q2,!s.excluded);
    }
    const words={'first-payment':['Primeira parcela','First payment'],interrupted:['Interrupção','Paused'],restored:['Restauração','Restored'],
      'second-delivery':['Recebimento de AU-P2','AU-P2 received'],replay:['Reenvio sem novo lançamento','Resent without a new entry'],compared:['Fontes comparadas','Sources compared'],
      'exclude-copy':['Linha excluída por repetir RC-301','Row excluded for reusing RC-301'],rejected:['USD 51 recusados','USD 51 rejected'],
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
    $('review').textContent=t('Reenvios sem duplicação','Resends without a duplicate')+' · '+s.replays+' / '+t('mín. 1','min. 1')+
      ' · '+t('Revisões','Reviews')+' '+(Number(s.attested)+Number(s.closed))+'/2';
    $('missing').checked=s.missing;
    $('missing').disabled=s.role!=='ops';
    if(s.role!=='ops'&&!ready()){
      info(t('Revisão bloqueada','Review blocked'),s.missing?t('Falta RC-502 para confirmar USD 50. Volte a Operações e recupere o comprovante.','USD 50 awaits verification. Return to Operations to recover receipt RC-502.'):
      t('Volte a Operações para concluir a recuperação, resolver as pendências e testar o reenvio.','Return to Operations to finish recovering the batch, resolve outstanding issues and test the resend.'));
      button(s.role==='treasury'?'attest':'close',s.role==='treasury'?t('Confirmar parcelas','Verify payments'):t('Aprovar fechamento','Approve close'),null,false,true);
      transfer('ops');return;
    }
    if(s.role==='treasury'){
      info(t('Conferir comprovantes','Check receipts'),t('Compare RC-301 e RC-502 com as linhas 2 e 3. Confirme apenas as duas parcelas originais, que somam USD 80.','Match RC-301 and RC-502 to rows 2 and 3. Verify the two original payments, totaling USD 80.'));
      if(!s.attested)button('attest',t('Confirmar parcelas','Verify payments'));
      else transfer('controller');
    } else if(s.role==='controller'){
      if(!s.attested){
        info(t('Falta a conferência da Tesouraria','Treasury review needed'),t('Passe pela Tesouraria para verificar os dois comprovantes antes de aprovar o fechamento.','Switch to Treasury to verify both receipts before approving the close.'));
        button('close',t('Aprovar fechamento','Approve close'),null,false,true);transfer('treasury');
      } else if(!s.closed){
        info(t('Aprovar o fechamento?','Approve the close?'),t('Os saldos batem com o extrato. T1 fecha em USD 112 e T2 em USD 151. Confira separadamente EUR ','The balances match the statement. Q1 closes at USD 112 and Q2 at USD 151. Check the separate EUR balance of ')+l.eur+'.');
        button('close',t('Aprovar fechamento','Approve close'));
      } else {
        info(t('Fechamento aprovado','Close approved'),t('Compare os custos e benefícios estimados para decidir se o piloto simulado deve avançar.','Compare projected costs and benefits to decide whether the simulated pilot should expand.'));
        button('evaluate',t('Avaliar viabilidade','Review business case'),()=>go('business'));
      }
    } else if(s.phase<4){
      const steps=[
        ['process',t('Conferir o primeiro trimestre','Check the first quarter'),t('Processe apenas os USD 30 recebidos em março. O aviso de USD 80 registra o valor solicitado.','Post the USD 30 received in March. The USD 80 notice records the full amount requested.'),t('Processar USD 30','Process USD 30')],
        ['interrupt',t('Simular uma falha','Simulate an interruption'),t('O primeiro trimestre fechou em USD 112. Interrompa o lote antes de registrar a parcela de abril.','The first quarter closed at USD 112. Interrupt the batch before posting the April payment.'),t('Interromper lote','Interrupt batch')],
        ['restore',t('Lote interrompido','Batch interrupted'),t('AU-P1 é a última parcela confirmada. USD 50 seguem pendentes em 1º de abril. Restaure o ponto salvo no navegador.','AU-P1 is the last verified payment. USD 50 is outstanding on April 1. Restore the checkpoint in this tab.'),t('Restaurar ponto salvo','Restore checkpoint')],
        ['send',t('Retomar o segundo trimestre','Resume the second quarter'),t('O lote recuperou AU-P1. Envie a parcela AU-P2 de 7 de abril e confira a planilha.','AU-P1 is back in the batch. Send the April 7 payment AU-P2 and check the spreadsheet.'),t('Enviar USD 50','Send USD 50')]];
      const [id,a,b,c]=steps[s.phase];info(a,b);button(id,c);
    } else {
      if(s.conflict){
        info(t('ID com valor divergente','Conflicting amount'),t('AU-P2 chegou de novo com USD 51. O lote recusou a alteração. A linha 3 mostra o valor original de USD 50.','The batch rejected the USD 51 version of AU-P2. Row 3 shows the original USD 50 amount.'));
        button('resolve',t('Manter original de USD 50','Keep USD 50 original'));return;
      }
      if(s.missing){
        info(t('Falta o comprovante','Receipt missing'),t('Sem RC-502, os USD 50 ficam fora do saldo confirmado. Recupere o comprovante para retomar a análise.','USD 50 is excluded from the verified balance until RC-502 is available. Recover the receipt to resume the review.'));
        button('recover-proof',t('Recuperar comprovante','Recover receipt'));
      } else if(!s.excluded){
        info(s.inspected?t('Mesmo comprovante','Same receipt'):t('Há uma cópia de USD 30','A USD 30 copy appeared'),
          s.inspected?t('RC-301 comprova a parcela AU-P1 de março, na linha 2. A linha 4 de abril repete o mesmo comprovante. Exclua a cópia do cálculo e preserve o lançamento original.','RC-301 backs the March payment AU-P1 in row 2. April’s row 4 cites the same receipt. Exclude the duplicate to keep the original payment in the balance.'):
          t('Se a linha 4 entrar no cálculo, o saldo sobe a USD 181. O extrato informa USD 151. Compare os comprovantes antes de excluir.','Counting row 4 would raise the balance to USD 181. The statement says USD 151. Compare receipts before excluding it.'));
        if(!s.inspected)button('inspect',t('Comparar linhas 2 e 4','Compare rows 2 and 4'));
        else button('exclude',t('Excluir a linha duplicada','Exclude duplicate row'));
      } else if(!s.replays){
        info(t('Testar o reenvio','Test the resend'),t('Reenvie AU-P2 e confira se o lote preserva o saldo, sem lançar a parcela novamente.','Send AU-P2 again and check that the balance stays the same.'));
      } else {
        info(t('Duas parcelas, USD 80','Two payments, USD 80'),t('O reenvio não gerou outro lançamento. Passe à próxima revisão.','Resending AU-P2 left the balance unchanged. Continue to the next review.'));
        transfer(s.attested?'controller':'treasury');
      }
      button('replay',t('Reenviar AU-P2','Resend AU-P2'),null,s.missing||!s.excluded||!!s.replays);
      button('conflict',t('Reenviar com USD 51','Resend with USD 51'),null,true);
    }
  }
  function canExpand(e){
    return ready()&&s.attested&&s.closed&&e.valid&&e.canExpand&&s.role==='controller';
  }
  function verdict(){
    const e=Value8.calc(s.org,s.raw), controller=s.role==='controller';
    $('gate').textContent=!e.valid?t('Corrija os campos indicados para registrar uma decisão.','Correct the marked fields to record a decision.'):
      !controller?t('Assuma o papel de controller para registrar sua decisão.','Switch to Controller to record a decision.'):
      !ready()||!s.closed?t('Para ampliar o piloto, volte a Fechamento. Resolva as pendências e conclua as revisões da Tesouraria e do controller.','To expand the pilot, return to Close. Resolve outstanding issues and complete the Treasury and Controller reviews.'):
      !e.canExpand?(e.assumptions.adoption===0?
        t('Com adesão zero, a simulação não prevê benefício. Ajuste a adesão esperada ou decida se o piloto deve ser corrigido ou interrompido.',
          'With zero adoption, the simulation projects no benefit. Update expected adoption or decide whether to correct or stop the pilot.'):
        t('Para ampliar, confira o benefício estimado, o prazo de retorno e a perda no cenário conservador. Ajuste as premissas ou decida se deve corrigir ou interromper o piloto.',
          'Before expanding, check the projected benefit, payback period and loss in the conservative case. Revise your assumptions or decide whether to correct or stop the pilot.')):
      t('O fechamento foi aprovado e os critérios econômicos foram atendidos. Escolha o próximo passo do piloto simulado.','The close was approved and the financial criteria were met. Choose the next step for the simulated pilot.');
    $('expand').disabled=!canExpand(e);
    $('stop').disabled=$('correct').disabled=!controller||!e.valid;
    $('export').disabled=!controller||!e.valid||!s.decision;
    for(const d of ['expand','correct','stop']) $(d).setAttribute('aria-pressed',String(s.decision===d));
    $('effect').textContent=s.decision===null?'':{
      expand:t('Ampliar o piloto com outro lote fictício.','Expand the pilot with another sample batch.'),
      correct:t('Corrigir as pendências e as premissas. Repetir o piloto antes de tomar uma nova decisão.','Resolve outstanding issues and revise the assumptions. Repeat the pilot before making a new decision.'),
      stop:t('Interromper o piloto simulado e voltar à planilha de controle.','Stop the simulated pilot and return to the control spreadsheet.')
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
      t('Os casos rodam no navegador sem cadastro. Fechamento abre o caso institucional.','Both sample cases run in this browser without sign-in. Close opens the institutional case.');
    if(!s)return;
    $('customer').textContent=company()+' · Aurora / A';
    $('role').value=s.role;
    $('title').textContent=view==='business'?t('Vale a pena ampliar o piloto?','Should we expand the pilot?'):t('Fechamento do segundo trimestre','Second-quarter close');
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
    paint();announce(s.missing?t('Sem RC-502, a parcela de USD 50 fica sem confirmação. Recupere o comprovante para aprovar o fechamento.','USD 50 cannot be verified without RC-502. Recover the receipt to approve the close.'):
      t('Comprovante recuperado. Conclua as revisões da Tesouraria e do controller.','Receipt recovered. Complete the Treasury and Controller reviews.'));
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
    const packet={version:'8.2',synthetic:true,periods:['2026-Q1','2026-Q2'],stage:['start','partial','interrupted','restored','delivered'][s.phase],
      units:{money:'BRL',horizonMonths:12,adoption:'%',conversion:'%',roi:'ratio',minutes:'per item',volume:'items/month'},calculation:'browser',org:s.org,client:company(),fund:'Aurora',investor:'A',
      language:lang,decision:s.decision,effect:$('effect').textContent,eligibility:$('gate').textContent,
      ledger:ledger(),notice:{id:'AU-C1',amount:80,currency:'USD',due:'2026-03-31'},
      statements:[{id:'AU-Q1',ccy:'USD',closing:112},{id:'AU-Q2',ccy:'USD',closing:151},{id:'AU-EUR-Q1',ccy:'EUR',closing:ledger().eur}],
      sources:sources(),history:s.log,review:{treasury:s.attested,controller:s.closed},economics,
      assumptions:economics.assumptions,
      limits:t('Simulação local. Papéis, comprovantes e benefícios fictícios. Sem autorização ou recuperação real.','Browser simulation. Fictional roles, receipts and benefits. No real authorization or system recovery.')};
    const url=URL.createObjectURL(new Blob([JSON.stringify(packet,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='fund-8-2-'+s.org+'.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
    announce(t('Download do resumo JSON iniciado.','Downloading the JSON summary.'));
  };
  addEventListener('pageshow',event=>{if(event.persisted)$('reset').click()});
  paint();
})();
