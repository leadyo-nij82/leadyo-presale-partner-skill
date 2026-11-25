(()=>{
 const root=document.querySelector('#s-community');if(!root)return;
 const nav=root.querySelector('.community-tabs');
 if(!nav)return;
 const equal=Boolean(nav.closest('.community-equal-tabs'));
 const tabs=[...nav.querySelectorAll('[role="tab"]')],desktop=matchMedia('(min-width:1001px)'),header=document.querySelector('header.hd');
 const vertical=()=>!equal && desktop.matches;
 const offset=()=>Math.ceil(header?.getBoundingClientRect().height||0)+(desktop.matches?20:0);
 function measure(){root.style.setProperty('--community-nav-top',offset()+'px');nav.setAttribute('aria-orientation',vertical()?'vertical':'horizontal');}
 measure();window.addEventListener('resize',measure);if(header)new ResizeObserver(measure).observe(header);
 function select(tab,focus){
  const changed=tab.getAttribute('aria-selected')!=='true';
  tabs.forEach(t=>{const active=t===tab;t.setAttribute('aria-selected',String(active));t.tabIndex=active?0:-1;const panel=document.getElementById(t.getAttribute('aria-controls'));panel.hidden=!active;panel.classList.toggle('site-is-hidden',!active);});
  if(focus)tab.focus({preventScroll:true});
  if(changed&&!equal){const target=root.querySelector('.community-panels');const clearance=offset()+(desktop.matches?0:nav.getBoundingClientRect().height+24);window.scrollTo({top:Math.max(0,target.getBoundingClientRect().top+window.scrollY-clearance),behavior:'instant'});}
 }
 tabs.forEach((tab,i)=>{tab.addEventListener('click',()=>select(tab,false));tab.addEventListener('keydown',e=>{let next;const forward=vertical()?'ArrowDown':'ArrowRight',back=vertical()?'ArrowUp':'ArrowLeft';if(e.key===forward)next=(i+1)%tabs.length;if(e.key===back)next=(i+tabs.length-1)%tabs.length;if(e.key==='Home')next=0;if(e.key==='End')next=tabs.length-1;if(next!==undefined){e.preventDefault();select(tabs[next],true);}});});
})();
