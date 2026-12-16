
"use strict";
const get = (id) => document.getElementById(id);
const text = (id, v) => { get(id).textContent = v; };
const br = new Intl.NumberFormat("pt-BR",{maximumFractionDigits:1});
const delta = new Intl.NumberFormat("pt-BR",{signDisplay:"exceptZero"});
const perc = (val) => br.format(val * 100) + "%";
const yesNo = ["No","Yes"], internetAddOn = ["No","No internet service","Yes"];
const formFields = {
  tenure:["Meses como cliente"], MonthlyCharges:["Cobrança mensal (US$)"], TotalCharges:["Total cobrado (US$)"],
  Contract:["Contrato",["Month-to-month","One year","Two year"]],
  InternetService:["Internet",["DSL","Fiber optic","No"]],
  PaymentMethod:["Forma de pagamento",["Bank transfer (automatic)","Credit card (automatic)","Electronic check","Mailed check"]],
  gender:["Categoria de gênero",["Female","Male"]], SeniorCitizen:["Pessoa idosa",[0,1]],
  Partner:["Possui parceiro(a)",yesNo], Dependents:["Possui dependentes",yesNo],
  PhoneService:["Telefone",yesNo],MultipleLines:["Múltiplas linhas",["No","No phone service","Yes"]],
  OnlineSecurity:["Segurança online",internetAddOn], OnlineBackup:["Backup online",internetAddOn],
  DeviceProtection:["Proteção do aparelho",internetAddOn],TechSupport:["Suporte técnico",internetAddOn],
  StreamingTV:["Streaming de TV",internetAddOn],StreamingMovies:["Streaming de filmes",internetAddOn],
  PaperlessBilling:["Fatura digital",yesNo],
};
const pt = {"Yes":"Sim","No":"Não","Female":"Feminino","Male":"Masculino",0:"Não",1:"Sim",
  "Month-to-month":"Mensal","One year":"Um ano","Two year":"Dois anos","Fiber optic":"Fibra óptica",
  "Bank transfer (automatic)":"Transferência auto.","Credit card (automatic)":"Cartão automático",
  "Electronic check":"Cheque eletrônico","Mailed check":"Cheque por correio",
  "No internet service":"Sem internet","No phone service":"Sem telefone"};
const base = {tenure:12,MonthlyCharges:70.5,TotalCharges:846,gender:"Female",SeniorCitizen:0,Partner:"No",
  Dependents:"No",PhoneService:"Yes",MultipleLines:"No",InternetService:"Fiber optic",OnlineSecurity:"No",
  OnlineBackup:"Yes",DeviceProtection:"No",TechSupport:"No",StreamingTV:"No",StreamingMovies:"No",
  Contract:"Month-to-month",PaperlessBilling:"Yes",PaymentMethod:"Electronic check"};
const examples = [
  {name:"A · Contrato mensal", payload:base},
  {name:"B · Contrato de dois anos", payload:{...base,gender:"Male",tenure:60,MonthlyCharges:25,TotalCharges:1500,
    Partner:"Yes",Dependents:"Yes",Contract:"Two year",InternetService:"No",OnlineSecurity:"No internet service",
    OnlineBackup:"No internet service",DeviceProtection:"No internet service",TechSupport:"No internet service",
    StreamingTV:"No internet service",StreamingMovies:"No internet service",PaymentMethod:"Credit card (automatic)"}},
  {name:"C · Internet DSL", payload:{...base,tenure:24,MonthlyCharges:50,TotalCharges:1200,InternetService:"DSL",
    Contract:"One year",OnlineSecurity:"Yes",TechSupport:"Yes",PaymentMethod:"Bank transfer (automatic)"}},
];
const profiles = examples.map(({payload}) => ({...payload}));
let current = 0, validation = null, latest = [];
const controls = {};
function option(value,label){ const e=document.createElement("option");e.value=value;e.textContent=label;return e; }
for (const [index,example] of examples.entries()){
  get("profile").append(option(index,example.name));
  const label=document.createElement("label"), input=document.createElement("input");
  input.type="checkbox";input.checked=true;input.value=index;
  label.append(input,document.createTextNode(example.name));
  get("checks").append(label);
}
for (const [index,[key,[label,choices]]] of Object.entries(formFields).entries()){
  const wrap=document.createElement("label"), control=document.createElement(choices?"select":"input");
  control.name=key;
  if (choices){for (const v of choices){control.append(option(v,pt[v]??v));}}
  else{control.type="number";control.required=true;control.min="0";control.step=key==="tenure"?"1":"any";}
  wrap.append(document.createTextNode(label),control);
  get(index<6?"key-fields":"other-fields").append(wrap);
  controls[key]=control;
  control.addEventListener("input",()=>{profiles[current][key]=typeof base[key]==="number"?
      (control.value===""?null:Number(control.value)):control.value;});
}
let revision = 0;
function invalidateResults(){
  revision++;
  latest = [];
  text("predictions","Para ver o resultado atual, calcule a previsão.");
}
function edited(){
  invalidateResults();
  status("Dados alterados. Calcule uma nova previsão.");
}
get("predict-form").addEventListener("input",event=>{if(event.target!==get("profile"))edited();});
get("checks").addEventListener("change",edited);
function loadProfile(){for(const key in controls){controls[key].value=profiles[current][key]??"";}}
get("profile").addEventListener("change",(event)=>{current=Number(event.target.value);loadProfile();edited();});
get("reset").addEventListener("click",()=>{profiles[current]={...examples[current].payload};loadProfile();invalidateResults();status("Perfil restaurado.");});
loadProfile();

function status(message,error=false){
  get("prediction-status").dataset.error=String(error);text("prediction-status",message);
}
function decision(){
  const threshold=Number(get("threshold").value)/100, ratio=get("ratio").value;
  text("threshold-value",perc(threshold));
  const area=get("predictions");
  if(latest.length){
    const list=document.createElement("ul"); list.className="results";
    for(const {name, result} of latest){
      const li=document.createElement("li");
      const probability=document.createElement("strong");probability.className="probability";
      probability.textContent=perc(result.probabilidade_churn);
      const flag=result.probabilidade_churn>=threshold?"sinalizar contato":"não sinalizar";
      li.append(name+": ",probability," · "+flag+" (API original: "+(result.previsao==="Yes"?"churn":"não churn")+")");
      list.append(li);
    }
    area.replaceChildren(list);
  }
  if(!validation)return;
  const rows=validation.curves[ratio], chosen=validation.selected_thresholds[ratio];
  const baseline=rows[50], selected=rows[Math.round(chosen*100)], active=rows[Number(get("threshold").value)];
  text("flagged",br.format(active.flagged));text("fn",br.format(active.fn));text("cost",br.format(active.cost_per_1000));
  text("change","Versus 50%: "+delta.format(active.fn-baseline.fn)+" FN; "+delta.format(active.flagged-baseline.flagged)+" contatos.");
  text("metrics-status",br.format(validation.validation_n)+" clientes em validação interna. Limiar selecionado no desenvolvimento: "+perc(chosen)+".");
  const table = get("comparison");table.replaceChildren();
  for(const [title,row] of [["Referência",baseline],["Por custo ("+ratio+":1)",selected],["Limiar atual",active]]){
    const tr=document.createElement("tr");
    const labels=[title,perc(row.threshold),perc(row.precision),perc(row.recall),perc(row.f1),row.fp,row.fn,row.flagged,br.format(row.cost_per_1000)];
    labels.forEach((value,i)=>{const c=document.createElement(i===0?"th":"td");if(i===0)c.scope="row";c.textContent=String(value);tr.append(c);});
    table.append(tr);
  }
}
get("threshold").addEventListener("input",decision);get("ratio").addEventListener("change",decision);
get("use-recommended").addEventListener("click",()=>{ if(!validation)return;
  get("threshold").value=String(Math.round(validation.selected_thresholds[get("ratio").value]*100));decision();});
fetch("/demo/validation.json").then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
  validation=data;get("use-recommended").disabled=false;decision();
}).catch(()=>text("metrics-status","Relatório indisponível. Ainda é possível simular suas previsões."));

function valid(i){
  const p=profiles[i];
  return ["tenure","MonthlyCharges","TotalCharges"].every(k=>p[k]!==null&&Number.isFinite(p[k])&&p[k]>=0)&&Number.isInteger(p.tenure);
}
async function predict(indices,batch){
  invalidateResults();
  const requestRevision = revision;
  if(!indices.length){status("Selecione ao menos um perfil para o lote.",true);return;}
  if(indices.length>100){status("O lote aceita no máximo 100 perfis.",true);return;}
  const invalid=indices.find(i=>!valid(i));
  if(invalid!==undefined){status("Corrija contrato e cobrança no perfil "+examples[invalid].name+".",true);return;}
  const statuses={413:"O tamanho máximo da requisição foi ultrapassado.",
    422:"Dados inválidos ou tamanho do lote fora dos limites. Revise os campos.",
    429:"Limite de requisições atingido. Tente em instantes.",
    503:"Serviço ou modelo indisponível no momento. Tente novamente mais tarde."};
  status("Calculando previsão…");get("predict").disabled=true;get("batch").disabled=true;
  const timeout=new AbortController();const timeoutId=setTimeout(()=>timeout.abort(),12000);
  try{
    const response=await fetch(batch?"/predict/batch":"/predict",{
      method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify(batch?{clientes:indices.map(i=>profiles[i])}:profiles[indices[0]]),signal:timeout.signal});
    if(requestRevision!==revision)return;
    if(!response.ok){status(statuses[response.status]??"O serviço não respondeu como esperado.",true);return;}
    const payload=await response.json(), results=batch?payload.previsoes:[payload];
    if(requestRevision!==revision)return;
    latest=indices.map((i,j)=>({name:examples[i].name,result:results[j]}));
    decision();status(batch?"Previsões em lote concluídas.":"Previsão concluída.");
  }catch{if(requestRevision===revision)status("Não foi possível conectar ao serviço de previsão. Tente novamente.",true);}
  finally{clearTimeout(timeoutId);get("predict").disabled=false;get("batch").disabled=false;}
}
get("predict-form").addEventListener("submit",(event)=>{event.preventDefault();predict([current],false);});
get("predict-form").addEventListener("invalid",()=>{invalidateResults();status("Revise os campos destacados no formulário.",true);},true);
get("batch").addEventListener("click",()=>predict(Array.from(get("checks").querySelectorAll("input:checked"),e=>Number(e.value)),true));
