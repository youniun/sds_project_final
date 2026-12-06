export default function ({parentElement, data, setStateValue}) {
  const svg = parentElement.querySelector('svg');
  const menu = parentElement.querySelector('select');
  const {regions, paths, metric, label, unit, digits, selected} = data;
  const ns = 'http://www.w3.org/2000/svg';
  const low = Math.min(...regions.map(r => r[metric]));
  const high = Math.max(...regions.map(r => r[metric]));
  const colors = metric === 'accidents' ? [[209,225,230],[42,94,119]] : [[236,221,207],[158,70,44]];
  const fmt = value => value.toLocaleString('ko-KR', {minimumFractionDigits:digits, maximumFractionDigits:digits}) + unit;
  const fill = value => 'rgb(' + colors[0].map((c,i) => Math.round(c+(colors[1][i]-c)*(value-low)/(high-low || 1))).join(',') + ')';
  const overlay = parentElement.querySelector('.selected');
  function select(name, notify=true) {
    menu.value = name;
    overlay.setAttribute('d', paths[name] || '');
    for (const p of svg.querySelectorAll('[data-name]')) {
      p.setAttribute('aria-pressed',String(p.dataset.name===name));
    }
    if (notify) setStateValue('region',name);
  }
  if (!menu.options.length) {
    menu.add(new Option('전국', '전국'));
    for (const row of regions) {
      const name=row.category;
      menu.add(new Option(name, name));
      const p=document.createElementNS(ns,'path');
      p.dataset.name=name;
      p.setAttribute('d',paths[name]);
      p.setAttribute('tabindex','0');
      p.setAttribute('role','button');
      p.setAttribute('aria-label',name);
      p.append(document.createElementNS(ns,'title'));
      p.onclick=()=>select(name);
      p.onkeydown=e=>{
        if(e.key==='Enter'||e.key===' ') {e.preventDefault(); select(name);}
      };
      svg.insertBefore(p,overlay);
    }
    menu.onchange=()=>select(menu.value);
  }
  for(const row of regions) {
    const p=svg.querySelector('[data-name="'+row.category+'"]');
    p.setAttribute('fill',fill(row[metric]));
    p.firstChild.textContent=row.category+' · '+label+' '+fmt(row[metric]);
  }
  parentElement.querySelector('.ramp').style.background='linear-gradient(to right,'+fill(low)+','+fill(high)+')';
  parentElement.querySelector('.low').textContent=fmt(low);
  parentElement.querySelector('.high').textContent=fmt(high);
  select(selected,false);
}
