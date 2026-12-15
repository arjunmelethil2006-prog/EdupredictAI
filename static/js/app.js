(() => {
const search=document.querySelector('#search'),global=document.querySelector('#global-search');
if(global && search) {
  global.value=search.value;
  global.addEventListener('keydown',e=>{
    if(e.key==='Enter'){e.preventDefault();search.value=global.value;search.form.requestSubmit();}
  });
}
const sidebar=document.querySelector('#sidebar'),toggle=document.querySelector('.menu-toggle');
if(toggle && sidebar){toggle.addEventListener('click',()=>{const open=sidebar.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open))});sidebar.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{sidebar.classList.remove('open');toggle.setAttribute('aria-expanded','false')}));document.addEventListener('click',e=>{if(!sidebar.contains(e.target)&&!toggle.contains(e.target)){sidebar.classList.remove('open');toggle.setAttribute('aria-expanded','false')}})}
document.querySelectorAll('.donut').forEach(d=>{let safe=Number(d.dataset.safe),attention=Number(d.dataset.attention),risk=Number(d.dataset.risk),total=safe+attention+risk;if(total){let a=safe/total*100,b=(safe+attention)/total*100;d.style.background='conic-gradient(#24a97e 0 '+a+'%,#e8ad3f '+a+'% '+b+'%,#e85168 '+b+'% 100%)'}});
const source=document.querySelector('#trend-data'),canvas=document.querySelector('#trend-chart'),empty=document.querySelector('#chart-empty');
if(!source||!canvas)return;const data=JSON.parse(source.textContent);
if(!data.labels.length||!data.attendance.concat(data.marks).some(v=>v!==null)){canvas.hidden=true;empty.hidden=false;return}
function draw(){const width=canvas.clientWidth,height=canvas.clientHeight,ratio=window.devicePixelRatio||1; if(!width||!height)return;canvas.width=width*ratio;canvas.height=height*ratio;const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio);const left=38,right=12,top=12,bottom=27,w=width-left-right,h=height-top-bottom;ctx.font='10px system-ui';ctx.textAlign='right';ctx.lineWidth=1;for(let i=0;i<=4;i++){let y=top+h*i/4;ctx.strokeStyle='#e1e8f4';ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(width-right,y);ctx.stroke();ctx.fillStyle='#72829a';ctx.fillText((100-i*25)+'%',left-6,y+3)}const pos=i=>left+(data.labels.length===1?w/2:i*w/(data.labels.length-1));ctx.textAlign='center';data.labels.forEach((label,i)=>{if(i===0||i===data.labels.length-1||i%Math.ceil(data.labels.length/5)===0){ctx.fillStyle='#72829a';ctx.fillText(label.slice(5),pos(i),height-7)}});function line(values,color){ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=2;ctx.beginPath();let started=false;values.forEach((v,i)=>{if(v===null){started=false;return}const x=pos(i),y=top+h*(1-v/100);if(started)ctx.lineTo(x,y);else ctx.moveTo(x,y);started=true});ctx.stroke();values.forEach((v,i)=>{if(v===null)return;ctx.beginPath();ctx.arc(pos(i),top+h*(1-v/100),3,0,Math.PI*2);ctx.fill()})}line(data.attendance,'#2463da');line(data.marks,'#895bd1')}
draw();window.addEventListener('resize',draw);
})();
