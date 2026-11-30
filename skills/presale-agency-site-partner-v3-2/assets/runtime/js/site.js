const heroEntry = document.querySelector('#s-top[data-hero-background-entry]');
if (heroEntry) {
 const image = heroEntry.querySelector('.hero-bg img');
 const markReady = () => {
  if (image.naturalWidth) heroEntry.classList.add('is-hero-image-ready');
 };
 if (image.complete) markReady();
 else image.addEventListener('load', markReady, {once:true});
}
'use strict';
(() => {
 const button=document.querySelector('.hd-menu-btn');
 const menu=document.querySelector('.hd-menu');
 const header=document.querySelector('.hd');
 if(header.hasAttribute('data-hero-overlay')&&!header.hasAttribute('data-preview-hero-surface')){
  const syncHeaderSurface=()=>header.classList.toggle('is-hero-top',window.scrollY<1);
  syncHeaderSurface();
  window.addEventListener('scroll',syncHeaderSurface,{passive:true});
  window.addEventListener('pageshow',syncHeaderSurface);

 }
 const drawerClose=menu.querySelector('.drawer-close');
 const menuLinks=[...menu.querySelectorAll('a')];
 const isOpen=()=>button.getAttribute('aria-expanded')==='true';
 function toggle(open,restoreFocus=false){
  button.setAttribute('aria-expanded',String(open));
  menu.inert=!open;
  menu.classList.toggle('is-open',open);
  header.classList.toggle('menu-open',open);
  if(open&&drawerClose)drawerClose.focus({preventScroll:true});
  if(!open&&restoreFocus)button.focus({preventScroll:true});
 }
 button.addEventListener('click',()=>toggle(!isOpen()));
 document.querySelector('.hd-dim').addEventListener('click',()=>toggle(false,true));
 drawerClose?.addEventListener('click',()=>toggle(false,true));
 if(drawerClose){
  matchMedia('(max-width: 1000px)').addEventListener('change',event=>{
   if(!event.matches&&isOpen())toggle(false);
  });
 }
 document.addEventListener('keydown',event=>{
  if(!isOpen())return;
  if(event.key==='Escape'){toggle(false,true);return;}
  if(event.key!=='Tab'||!drawerClose)return;
  const last=menuLinks.at(-1);
  if(event.shiftKey&&document.activeElement===drawerClose&&last){
   event.preventDefault();last.focus();
  }else if(!event.shiftKey&&document.activeElement===last){
   event.preventDefault();drawerClose.focus();
  }
 });
 menuLinks.forEach(a=>a.addEventListener('click',()=>toggle(false,a.protocol==='tel:')));
 function syncMenuSelection(){
  const links=menuLinks.filter(a=>a.protocol!=='tel:');
  const current=new URL(location.href);
  const pathOf=url=>url.pathname.replace(/\/index\.html$/,'/');
  const match=links.find(a=>{const url=new URL(a.href);return pathOf(url)===pathOf(current)&&url.hash&&url.hash===current.hash;})
   ||links.find(a=>{const url=new URL(a.href);return pathOf(url)===pathOf(current)&&!url.hash;});
  links.forEach(a=>{a.removeAttribute('aria-current');if(a===match)a.setAttribute('aria-current',new URL(a.href).hash?'location':'page');});
 }
 syncMenuSelection();
 window.addEventListener('hashchange',syncMenuSelection);
 document.querySelectorAll('.reservation-form').forEach(form=>{
  const phone=form.elements.phone;
  phone.addEventListener('input',()=>{let value=phone.value.replace(/\D/g,'').slice(0,11);phone.value=value.length>7?value.slice(0,3)+'-'+value.slice(3,7)+'-'+value.slice(7):value.length>3?value.slice(0,3)+'-'+value.slice(3):value;});
  form.addEventListener('submit',event=>{event.preventDefault();if(!form.reportValidity())return;const result=form.querySelector('.form-result');result.textContent='※ 입력 형식을 확인했습니다. 시안이므로 실제 예약은 접수되지 않았으며 입력 정보는 전송·저장되지 않았습니다.';result.hidden=false;});
  form.querySelector('button[type=submit]').disabled=false;
 });
})();

// Each multi-type viewer keeps its own selected tab and panel.
document.querySelectorAll('.unit-type-viewer').forEach(viewer=>{
 const tabs=[...viewer.querySelectorAll('[role="tab"]')];
 const panels=[...viewer.querySelectorAll('[role="tabpanel"]')];
 const tabList=viewer.querySelector('.unit-tabs');
 if(!tabList)return;
 let selectedIndex=0;
 function select(index,focus=false){
  selectedIndex=index;
  tabs.forEach((tab,i)=>{tab.setAttribute('aria-selected',String(i===index));tab.tabIndex=i===index?0:-1;panels[i].hidden=i!==index;panels[i].classList.toggle('site-is-hidden',i!==index);});
  if(focus)tabs[index].focus({preventScroll:true});
 }
 tabs.forEach((tab,index)=>{
  tab.addEventListener('click',()=>select(index));
  tab.addEventListener('keydown',event=>{
   let next=index;
   if(event.key==='ArrowRight')next=(index+1)%tabs.length;
   else if(event.key==='ArrowLeft')next=(index+tabs.length-1)%tabs.length;
   else if(event.key==='ArrowUp'||event.key==='ArrowDown'){
    const columns=Number(getComputedStyle(tab.parentElement).getPropertyValue('--unit-columns'));
    if(!columns)return;
    next=index+(event.key==='ArrowUp'?-columns:columns);
    if(next<0||next>=tabs.length)return;
   }
   else if(event.key==='Home')next=0;
   else if(event.key==='End')next=tabs.length-1;
   else return;
   event.preventDefault();select(next,true);
  });
 });
 let touchStart;
 tabList.addEventListener('touchstart',event=>{
  touchStart=event.touches.length===1?event.touches[0]:null;
 },{passive:true});
 tabList.addEventListener('touchcancel',()=>{touchStart=null;},{passive:true});
 tabList.addEventListener('touchend',event=>{
  const start=touchStart;
  touchStart=null;
  if(!start||event.touches.length)return;
  const end=[...event.changedTouches].find(point=>point.identifier===start.identifier);
  if(!end)return;
  const horizontal=end.clientX-start.clientX;
  const vertical=end.clientY-start.clientY;
  if(Math.abs(horizontal)<40||Math.abs(horizontal)<1.5*Math.abs(vertical))return;
  event.preventDefault();
  const step=horizontal<0?1:-1;
  select((selectedIndex+step+tabs.length)%tabs.length);
 },{passive:false});
 select(0);
});

// Property-independent building navigation: no fixed block IDs or two-tab arithmetic.
document.querySelectorAll('.building-viewer').forEach(viewer=>{
 const blocks=window.PRESALE_BLOCKS||[];
 const tabs=[...viewer.querySelectorAll('.building-tabs [role=tab]')];
 const select=viewer.querySelector('.building-select');
 let active=blocks[0];
 if(!active||!select)return;
 const show=()=>{
  const b=active.buildings.find(x=>x.id===select.value);if(!b)return;
  viewer.querySelector('.building-caption h3').textContent=b.id+'동';
  viewer.querySelector('.building-caption p').textContent=b.type_note || b.types.join(' · ');
  const image=viewer.querySelector('.building-chart img'),link=viewer.querySelector('.building-chart a');
  image.width=b.width;image.height=b.height;image.src=b.image;image.alt=active.label+' '+b.id+'동 동·호수표';link.href=b.image;link.setAttribute('aria-label',image.alt+' 크게 보기');
 };
 const choose=(i,focus=false)=>{
  active=blocks[i];
  tabs.forEach((t,j)=>{t.setAttribute('aria-selected',String(i===j));t.tabIndex=i===j?0:-1});
  viewer.querySelector('#building-panel').setAttribute('aria-labelledby',tabs[i].id);
  select.replaceChildren(...active.buildings.map(b=>new Option(b.id+'동',b.id)));
  const full=viewer.querySelector('.building-full');full.href=active.sheet;full.textContent=active.label+' 전체 동·호수표 보기';show();if(focus)tabs[i].focus();
 };
 tabs.forEach((t,i)=>{
  t.addEventListener('click',()=>choose(i));
  t.addEventListener('keydown',ev=>{let n=i;
   if(ev.key==='ArrowRight')n=(i+1)%tabs.length;else if(ev.key==='ArrowLeft')n=(i-1+tabs.length)%tabs.length;
   else if(ev.key==='Home')n=0;else if(ev.key==='End')n=tabs.length-1;else return;
   ev.preventDefault();choose(n,true);
  });
 });
 select.addEventListener('change',show);choose(0);
});

// Native horizontal scrolling handles touch gestures and keeps the figures accessible.
document.querySelectorAll('.gallery-carousel').forEach(carousel => {
 const track = carousel.querySelector('.gallery-carousel-track');
 const slides = [...track.children];
 const controls = carousel.querySelector('.gallery-carousel-controls');
 const previous = controls.querySelector('.gallery-carousel-prev');
 const next = controls.querySelector('.gallery-carousel-next');
 const position = controls.querySelector('.gallery-carousel-position');

 if (carousel.hasAttribute('data-gallery-loop')) {
  let index = 0;
  let touchStart;
  const slots = ['previous', 'current', 'next'];
  const links = slides.map(slide => slide.querySelector('.source-gallery-link'));
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let animations = [];

  function render(offset) {
   const before = offset && !reducedMotion.matches
    ? links.map((link, i) => slides[i].hidden ? null : link.getBoundingClientRect())
    : [];
   animations.forEach(animation => animation.cancel());
   animations = [];
   index = (index + offset + slides.length) % slides.length;
   slides.forEach((slide, i) => {
    const distance = (i - index + slides.length + 1) % slides.length;
    slide.hidden = distance >= slots.length;
    if (slide.hidden) delete slide.dataset.loopSlot;
    else {
     slide.dataset.loopSlot = slots[distance];
     const link = links[i];
     const centered = distance === 1;
     if (link.hasAttribute('data-image-lightbox')) {
      const alt = link.querySelector('img').alt;
      link.setAttribute('aria-label', alt + (centered ? ' 크게 보기' : ' 가운데로 이동'));
      if (centered) link.setAttribute('aria-haspopup', 'dialog');
      else link.removeAttribute('aria-haspopup');
     }
    }
   });
   position.textContent = (index + 1) + ' / ' + slides.length;
   if (!before.length) return;
   links.forEach((link, i) => {
    if (slides[i].hidden) return;
    const from = before[i];
    const to = link.getBoundingClientRect();
    if (!to.width || !to.height) return;
    const start = from
     ? {transform: `translate(${from.left - to.left}px, ${from.top - to.top}px) scale(${from.width / to.width}, ${from.height / to.height})`}
     : {opacity: 0};
    animations.push(link.animate([start, {transform: 'none', opacity: 1}], {
     duration: 480, easing: 'cubic-bezier(.06,.5,.22,1)'
    }));
   });
  }

  track.addEventListener('click', event => {
   const link = event.target.closest('.source-gallery-link[data-image-lightbox]');
   const slot = link?.closest('figure')?.dataset.loopSlot;
   if (slot !== 'previous' && slot !== 'next') return;
   event.preventDefault();
   event.stopPropagation();
   render(slot === 'previous' ? -1 : 1);
  });
  previous.addEventListener('click', () => render(-1));
  next.addEventListener('click', () => render(1));
  track.addEventListener('touchstart', event => {
   touchStart = event.touches.length === 1 ? event.touches[0] : null;
  }, {passive: true});
  track.addEventListener('touchcancel', () => { touchStart = null; }, {passive: true});
  track.addEventListener('touchend', event => {
   if (!touchStart) return;
   const touchEnd = event.changedTouches[0];
   const dx = touchEnd.clientX - touchStart.clientX;
   const dy = touchEnd.clientY - touchStart.clientY;
   touchStart = null;
   if (Math.abs(dx) < 36 || Math.abs(dx) <= Math.abs(dy)) return;
   event.preventDefault();
   render(dx < 0 ? 1 : -1);
  }, {passive: false});
  render(0);
  carousel.setAttribute('data-loop-ready', '');
  controls.hidden = false;
  return;
 }

 function currentIndex() {
  const firstLeft = slides[0].getBoundingClientRect().left;
  const width = slides[0].getBoundingClientRect().width;
  return width ? Math.min(slides.length - 1, Math.max(0, Math.round((track.getBoundingClientRect().left - firstLeft) / width))) : 0;
 }
 function update() {
  const index = currentIndex();
  const label = (index + 1) + ' / ' + slides.length;
  if (position.textContent !== label) position.textContent = label;
  previous.setAttribute('aria-disabled', String(index === 0));
  next.setAttribute('aria-disabled', String(index === slides.length - 1));
 }
 function move(offset) {
  const slide = slides[currentIndex() + offset];
  if (!slide) return;
  const left = track.scrollLeft + slide.getBoundingClientRect().left - track.getBoundingClientRect().left;
  track.scrollTo({left, behavior: 'instant'});
  update();
 }
 previous.addEventListener('click', () => move(-1));
 next.addEventListener('click', () => move(1));
 track.addEventListener('scroll', update, {passive: true});
 new ResizeObserver(update).observe(track);
 controls.hidden = false;
 update();
});
