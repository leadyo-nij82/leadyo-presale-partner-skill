'use strict';
(()=>{
 const dialog=document.getElementById('image-lightbox');if(!dialog)return;
 const holder=dialog.querySelector('.image-lightbox-image'),status=dialog.querySelector('.image-lightbox-status');
 const hint=dialog.querySelector('.image-lightbox-hint');
 const defaultHint=hint.textContent;
 let trigger=null,previousOverflow='',generation=0;
 const close=()=>{if(dialog.open)dialog.close();};
 dialog.querySelector('.image-lightbox-close').addEventListener('click',close);
 holder.addEventListener('click',close);
 dialog.addEventListener('click',event=>{if(event.target===dialog)close();});
 dialog.addEventListener('close',()=>{
  generation++;holder.replaceChildren();status.textContent='';hint.textContent=defaultHint;
  dialog.removeAttribute('data-long-image');
  document.documentElement.style.overflow=previousOverflow;trigger?.focus({preventScroll:true});
 });
 document.addEventListener('click',event=>{
  const anchor=event.target.closest('a[href]');
  if(!anchor||anchor.hasAttribute('download')||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
  const url=new URL(anchor.href,location.href);
  if(!/\.(png|jpe?g|webp|gif|svg)$/i.test(url.pathname)||!['http:','https:','file:'].includes(url.protocol))return;
  event.preventDefault();trigger=anchor;previousOverflow=document.documentElement.style.overflow;document.documentElement.style.overflow='hidden';
  const request=++generation,image=new Image();image.alt=anchor.querySelector('img')?.alt||anchor.getAttribute('aria-label')||anchor.textContent.trim()||'확대 이미지';
  status.textContent='이미지를 불러오는 중입니다.';holder.replaceChildren();dialog.showModal();dialog.querySelector('.image-lightbox-close').focus();
  image.onload=()=>{
   if(generation!==request||!dialog.open)return;
   image.width=image.naturalWidth;image.height=image.naturalHeight;
   const longImage=image.height>image.width*3;
   dialog.toggleAttribute('data-long-image',longImage);
   if(longImage)hint.textContent='세로로 스크롤해 전체 이미지를 확인할 수 있습니다.';
   holder.replaceChildren(image);holder.scrollTop=0;status.textContent='';
  };
  image.onerror=()=>{if(generation===request&&dialog.open)status.textContent='이미지를 불러오지 못했습니다. 닫은 뒤 다시 시도해 주세요.';};
  image.src=url.href;
 });
})();
