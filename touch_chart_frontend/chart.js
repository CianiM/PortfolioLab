/* Portfolio Lab: isolated client-side renderer. Only the Streamlit render/height
   protocol is used. Interactions do not send values or financial data upstream. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const root=$("root"), panel=$("panel"), plot=$("plot"), status=$("status");
  const legend=$("legend"), floating=$("floating-values"), periodButtons=[...document.querySelectorAll(".period")];
  const expand=$("expand"), L=window.LightweightCharts;
  let chart=null, payload=null, renderedId=null, pending=null, series=[], heightSent=0;
  let selectedDate=null, expanded=false, resizeId=0, fitNeeded=false;
  const number=new Intl.NumberFormat("it-IT",{minimumFractionDigits:2,maximumFractionDigits:2});
  const axisNumber=new Intl.NumberFormat("it-IT",{maximumFractionDigits:2});
  const dayFormat=new Intl.DateTimeFormat("it-IT",{day:"2-digit",month:"2-digit",year:"numeric",timeZone:"UTC"});

  function post(type,props={}) {
    if(window.parent!==window) window.parent.postMessage({isStreamlitMessage:true,type,...props},"*");
  }
  function frameHeight(){
    const h=Math.ceil(root.getBoundingClientRect().height);
    if(h>0 && h!==heightSent){heightSent=h;post("streamlit:setFrameHeight",{height:h});}
  }
  function dateString(t){
    if(typeof t==="string") return t;
    if(typeof t==="number") return new Date(t*1000).toISOString().slice(0,10);
    if(t&&Number.isInteger(t.year)) return [t.year,String(t.month).padStart(2,"0"),String(t.day).padStart(2,"0")].join("-");
    return null;
  }
  function formatDate(s){return s?dayFormat.format(new Date(s+"T00:00:00Z")):"—";}
  function valueText(v,precise=true){
    if(!Number.isFinite(v)) return "—";
    const text=(precise?number:axisNumber).format(v);
    return payload.unit==="EUR"?"€ "+text:payload.unit==="%"?text+" %":text;
  }
  function clearPeriod(){
    periodButtons.forEach(b=>b.setAttribute("aria-pressed","false"));
  }
  function activatePeriod(button){
    clearPeriod();button.setAttribute("aria-pressed","true");
  }
  function updateReadout(day){
    if(!payload) return;
    selectedDate=day || payload.dates[payload.dates.length-1];
    $("readout-date").textContent="Valori al "+formatDate(selectedDate);
    series.forEach(s=>s.valueEl.textContent=valueText(s.values.get(selectedDate)));
  }
  function showTracking(param){
    const day=dateString(param.time);
    updateReadout(day);
    if(!day||!param.point||!Number.isFinite(param.point.x)){
      floating.hidden=true;return;
    }
    const items=series.filter(s=>s.visible);
    const date=document.createElement("div");date.className="floating-date";date.textContent=formatDate(day);
    const rows=[date];
    for(const s of items.slice(0,8)){
      const row=document.createElement("div");row.className="floating-row";
      const label=document.createElement("span");label.className="floating-name";
      label.style.color=s.item.color;label.textContent=s.item.name;
      const val=document.createElement("span");val.className="floating-num";val.textContent=valueText(s.values.get(day));
      row.append(label,val);rows.push(row);
    }
    if(items.length>8){
      const more=document.createElement("div");more.className="floating-more";
      more.textContent="+"+(items.length-8)+" serie nella legenda";rows.push(more);
    }
    floating.replaceChildren(...rows);
    floating.classList.toggle("right",param.point.x<plot.clientWidth/2);
    floating.hidden=false;
  }
  function updateVisible(range){
    if(!payload) return;
    const from=dateString(range?.from)||payload.dates[0];
    const to=dateString(range?.to)||payload.dates[payload.dates.length-1];
    $("visible-range").textContent=formatDate(from)+" – "+formatDate(to);
  }
  function fullRange(){
    if(!chart) return;
    chart.timeScale().fitContent();
    activatePeriod(periodButtons[periodButtons.length-1]);
    updateVisible(chart.timeScale().getVisibleRange());
    updateReadout(null);floating.hidden=true;
  }
  function shiftMonth(day,months) {
    const d=new Date(day+"T00:00:00Z"), oldDay=d.getUTCDate();
    d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth()-months);
    const last=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate();
    d.setUTCDate(Math.min(oldDay,last));
    return d.toISOString().slice(0,10);
  }
  function pickPeriod(button){
    if(!chart) return;
    activatePeriod(button);
    if(button.dataset.months==="all"){fullRange();return;}
    const dates=payload.dates, last=dates[dates.length-1];
    const cutoff=shiftMonth(last,Number(button.dataset.months));
    // The series contains monthly closes, not daily observations.
    // Always include at least two observations where available.
    let index=dates.findIndex(d=>d>=cutoff);
    if(index<0) index=dates.length-1;
    index=Math.max(0,Math.min(index,dates.length-2));
    if(index===0){chart.timeScale().fitContent();}
    else chart.timeScale().setVisibleRange({from:dates[index],to:last});
    updateVisible(chart.timeScale().getVisibleRange());updateReadout(null);floating.hidden=true;
  }
  function setExpanded(value) {
    expanded=value;
    root.classList.toggle("expanded",value);
    const h=Math.max(360,Math.min(750,Math.round((window.screen.availHeight||800)*0.68)));
    root.style.setProperty("--expanded-height",h+"px");
    expand.textContent=value?"Riduci":"Espandi";
    expand.setAttribute("aria-expanded",String(value));
    requestAnimationFrame(resize);
  }
  async function toggleExpand(){
    if(expanded){
      if(document.fullscreenElement && document.exitFullscreen) {
        try{await document.exitFullscreen();}catch(_){}
      }
      setExpanded(false);return;
    }
    setExpanded(true);
    // The embedded iframe or iOS Safari may not permit arbitrary-element
    // fullscreen. The in-page enlargement is always available as a fallback.
    if(document.fullscreenEnabled && root.requestFullscreen){
      try{await root.requestFullscreen();}catch(_){}
    }
  }
  function fail(message){
    if(chart){chart.remove();chart=null;}
    pending=null;renderedId=null;series=[];
    panel.hidden=true;status.hidden=false;status.className="error";
    status.textContent=message+" Seleziona «Plotly classico» nei risultati per consultare i grafici.";
    frameHeight();
  }
  function makeLegend(item,api){
    const button=document.createElement("button");
    button.type="button";button.className="legend-item";button.setAttribute("aria-pressed","true");
    const swatch=document.createElement("span");swatch.className="swatch";
    swatch.style.borderColor=item.color;swatch.style.borderTopStyle=item.style===0?"solid":(item.style===1||item.style===4?"dotted":"dashed");
    const label=document.createElement("span");label.className="legend-name";label.textContent=item.name;
    const val=document.createElement("span");val.className="legend-value";val.textContent="—";
    button.append(swatch,label,val);legend.append(button);
    const s={item,api,valueEl:val,button,visible:true,values:new Map(item.points.map(p=>[p.time,p.value]))};
    button.addEventListener("click",()=>{
      if(s.visible && series.filter(x=>x.visible).length===1) return;
      s.visible=!s.visible;
      api.applyOptions({visible:s.visible});
      button.setAttribute("aria-pressed",String(s.visible));
    });
    return s;
  }
  function validate(p) {
    if(!p||p.schema!=="portfolio_lab_touch/v1"||typeof p.chart_id!=="string"||
       !Array.isArray(p.dates)||p.dates.length===0||!Array.isArray(p.series)||!p.series.length||
       !["EUR","%","Indice"].includes(p.unit)) throw new Error("payload");
  }
  function build(p) {
    if(!L||typeof L.createChart!=="function") throw new Error("libreria mancante");
    if(chart)chart.remove();
    chart=null;series=[];legend.replaceChildren();floating.hidden=true;payload=p;selectedDate=null;
    setExpanded(false);
    chart=L.createChart(plot,{
      width:Math.max(1,plot.clientWidth),height:Math.max(1,plot.clientHeight),
      layout:{background:{type:L.ColorType.Solid,color:"#0D1420"},textColor:"#E8EFF8",fontSize:12,attributionLogo:true},
      grid:{vertLines:{color:"#253044"},horzLines:{color:"#253044"}},
      rightPriceScale:{borderColor:"#415065",scaleMargins:{top:0.1,bottom:0.12}},
      timeScale:{borderColor:"#415065",timeVisible:false,secondsVisible:false,fixLeftEdge:true,fixRightEdge:true,minBarSpacing:0.5,lockVisibleTimeRangeOnResize:true},
      handleScroll:{mouseWheel:false,pressedMouseMove:true,horzTouchDrag:true,vertTouchDrag:false},
      handleScale:{mouseWheel:true,pinch:true,axisPressedMouseMove:{time:true,price:false},axisDoubleClickReset:true},
      kineticScroll:{mouse:true,touch:true},
      trackingMode:{exitMode:L.TrackingModeExitMode.OnTouchEnd},
      crosshair:{mode:L.CrosshairMode.Normal},
      localization:{locale:"it-IT",dateFormat:"dd/MM/yyyy",priceFormatter:v=>valueText(v,false)}
    });
    for(const item of p.series){
      const api=chart.addSeries(L.LineSeries,{color:item.color,lineStyle:item.style,lineWidth:2,
        lastValueVisible:false,priceLineVisible:false,crosshairMarkerRadius:4,
        pointMarkersVisible:item.points.filter(point=>Number.isFinite(point.value)).length===1,
        priceFormat:{type:"custom",minMove:0.01,formatter:v=>valueText(v,false)}});
      api.setData(item.points);
      series.push(makeLegend(item,api));
    }
    if(p.zero_line) series[0].api.createPriceLine({price:0,color:"#8091a7",lineWidth:1,lineStyle:L.LineStyle.Dotted,axisLabelVisible:false});
    chart.subscribeCrosshairMove(showTracking);
    chart.timeScale().subscribeVisibleTimeRangeChange(updateVisible);
    $("unit").textContent=p.unit==="Indice"?"Base 100":p.unit;
    renderedId=p.chart_id;
    fullRange();fitNeeded=true;resize();frameHeight();
  }
  function resize(){
    // Tabs may be mounted but initially hidden by Streamlit.
    // Wait for a measurable viewport before building or resizing the canvas.
    const w=plot.clientWidth,h=plot.clientHeight;
    if(w<20||h<20){frameHeight();return;}
    if(pending){
      const p=pending;pending=null;
      try{build(p);}catch(_){fail("Impossibile inizializzare il grafico touch.");}
      return;
    }
    if(chart){
      chart.resize(w,h);
      if(fitNeeded){fitNeeded=false;fullRange();}
    }
    frameHeight();
  }
  function receive(p){
    try{validate(p);}catch(_){fail("Dati del grafico incompatibili.");return;}
    if(p.chart_id===renderedId && chart){frameHeight();return;}
    if(pending?.chart_id===p.chart_id)return;
    pending=p;
    status.hidden=true;panel.hidden=false;
    resize();
  }
  periodButtons.forEach(b=>b.addEventListener("click",()=>pickPeriod(b)));
  expand.addEventListener("click",toggleExpand);
  document.addEventListener("fullscreenchange",()=>{if(!document.fullscreenElement&&expanded)setExpanded(false);});
  plot.addEventListener("pointerdown",clearPeriod,{passive:true});
  plot.addEventListener("wheel",clearPeriod,{passive:true});
  plot.addEventListener("touchend",()=>{floating.hidden=true;},{passive:true});
  plot.addEventListener("touchcancel",()=>{floating.hidden=true;},{passive:true});
  // Do not block touch events with custom listeners: the chart's built-in
  // horizontal drag, pinch, and vertical page-scroll policy own gestures.
  const queueResize=()=>{cancelAnimationFrame(resizeId);resizeId=requestAnimationFrame(resize);};
  if(window.ResizeObserver){const observer=new ResizeObserver(queueResize);observer.observe(root);observer.observe(plot);}
  window.addEventListener("resize",queueResize);
  window.addEventListener("message",e=>{
    if(e.source!==window.parent||e.data?.type!=="streamlit:render")return;
    receive(e.data.args?.payload);
  });
  post("streamlit:componentReady",{apiVersion:1});
  frameHeight();
})();
