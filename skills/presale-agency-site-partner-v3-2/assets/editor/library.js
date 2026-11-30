const library = (() => {
 const groups = [
  ['홈 상단', ['header','hero','benefits','event']],
  ['단지·입지', ['overview','video','location','premium','siteplan','landscape','buildings','community']],
  ['상품·방문', ['units','interior','faq','reservation','directions']],
  ['페이지 공통', ['footer','page-hero']]
 ];
 const summaries = {
  'hero-default':'한 장의 배경 위에 현장명과 핵심 정보 배치',
  'hero-day-night':'주간·야간 이미지를 전환',
  'hero-vertical-cards':'세로로 쌓은 카드에 핵심 정보 표시',
  'hero-expanded':'배경과 핵심 정보 카드를 넓게 배치',
  'interior-default':'사진을 두 열로 배치',
  'interior-alternating':'사진과 설명이 좌우로 교차',
  'interior-feature':'대표 사진을 넓게 강조',
  'interior-grid':'같은 크기의 사진을 세 열로 배치',
  'interior-carousel':'한 장씩 넘겨서 확인',
  'interior-carousel-loop':'양옆 사진을 보며 연속으로 넘김',
  'footer-manager-notice':'대표번호 아래 관리자 이름 표시',
  'page-hero-default':'제목 중심의 상세 페이지 상단',
  'page-hero-image':'배경 이미지 위에 상세 페이지 제목 배치'
 };
 const sections = new Map();
 const selectedBySection = new Map();
 for (const item of catalog) {
  if (!sections.has(item.category)) sections.set(item.category, {label:item.label, code:item.sectionCode, items:[]});
  sections.get(item.category).items.push(item);
 }
 const detailTypes = window.PAGE_HERO_TYPES.map(item => ({...item, category:'page-hero', label:'상세 페이지 히어로'}));
 sections.set('page-hero', {label:'상세 페이지 히어로', code:detailTypes[0].sectionCode, items:detailTypes});
 const allTypes = [...catalog, ...detailTypes];
 const usedCategories = new Set(groups.flatMap(([,keys]) => keys));
 const others = [...sections.keys()].filter(key => !usedCategories.has(key));
 if (others.length) groups.push(['기타', others]);

 let category = 'hero';
 let picked;
 let scroll = 0;
 let visibleCards = [];

 const normalize = value => value.normalize('NFKC').toLocaleLowerCase('ko').replace(/[\s·_\p{Dash_Punctuation}]/gu, '');
 const displayName = item => item.name + (item.status === 'compatibility' ? ' · 호환형' : '');
 const search = $('library-search');
 const variants = $('variants');
 const categoryList = $('categories');
 const sectionSelect = $('library-section-select');

 function openSection(key) {
  category = key;
  search.value = '';
  render();
  window.scrollTo(0, 0);
 }
 sectionSelect.onchange = () => openSection(sectionSelect.value);

 for (const [name, keys] of groups) {
  const group = document.createElement('div');
  const options = document.createElement('optgroup');
  options.label = name;
  group.className = 'library-nav-group';
  const heading = document.createElement('h3');
  heading.textContent = name;
  group.append(heading);
  for (const key of keys) {
   const section = sections.get(key);
   if (!section) continue;
   const button = document.createElement('button');
   const label = document.createElement('span');
   const code = document.createElement('code');
   button.type = 'button';
   button.dataset.category = key;
   code.className = 'section-code';
   code.textContent = section.code;
   label.textContent = section.label;
   button.append(label, code);
   button.onclick = () => openSection(key);
   group.append(button);
   options.append(new Option(section.label, key));
  }
  categoryList.append(group);
  sectionSelect.append(options);
 }

 function select(item, remember = false) {
  picked = item;
  $('library-selection').hidden = !item;
  if (item) {
   if (remember) selectedBySection.set(item.category, item.id);
   $('selected-type-name').textContent = displayName(item);
   $('selected-type-code').textContent = item.code;
  }
  for (const button of visibleCards) button.setAttribute('aria-pressed', String(button.dataset.typeCode === item?.code));
 }

 function render() {
  const section = sections.get(category);
  const terms = search.value.trim().split(/\s+/).map(normalize).filter(Boolean);
  const searching = terms.length > 0;
  const exactType = terms.length === 1 && allTypes.find(item => normalize(item.code) === terms[0]);
  const rows = exactType ? [exactType] : searching ? allTypes.filter(item => {
   const fields = [item.label, displayName(item), item.code, item.sectionCode, summaries[item.id] || ''].map(normalize);
   return terms.every(term => fields.some(field => field.includes(term)));
  }) : section.items;
  const initial = rows.find(item => item.id === (searching ? picked?.id : selectedBySection.get(category))) ||
   (!searching && rows.find(item => item.preferred)) || rows[0];
  $('library-heading').textContent = searching ? '검색 결과' : section.label;
  $('library-group').textContent = searching ? '라이브러리' : '라이브러리 / ' + groups.find(([,keys]) => keys.includes(category))[0];
  $('library-section-code').hidden = searching;
  $('library-section-code').textContent = section.code;
  $('library-count').textContent = rows.length + '개 유형' + (rows.length ? ' · PC 배치 미리보기' : '');
  $('library-empty').hidden = rows.length > 0;
  sectionSelect.value = category;
  categoryList.querySelectorAll('button').forEach(button =>
   button.setAttribute('aria-pressed', String(!searching && button.dataset.category === category)));
  visibleCards = rows.map(item => typeButton(item, item === initial, () => select(item, true), summaries[item.id]));
  variants.replaceChildren(...visibleCards);
  select(initial);
 }

 search.addEventListener('input', render);
 document.addEventListener('keydown', event => {
  const inControl = event.target.closest?.('input, textarea, select, [contenteditable]');
  if (workspace === 'library' && event.key === '/' && !inControl && !event.ctrlKey && !event.metaKey && !event.altKey) {
   event.preventDefault();
   search.focus();
  }
 });
 $('edit-type').onclick = () => {
  if (picked.category === 'page-hero') openDetail(detailEditor.lastHero(), true, picked.id);
  else openShared(picked.id);
 };
 return {
  render,
  rememberScroll: () => { scroll = window.scrollY; },
  restoreScroll: () => {
   (visibleCards.find(button => button.dataset.typeCode === picked?.code) || $('library-heading')).focus({preventScroll:true});
   window.scrollTo({top:scroll,behavior:'instant'});
  }
 };
})();

function typeButton(item, active, action, summary) {
 const button = document.createElement('button');
 const preview = document.createElement('span');
 preview.className = 'variant-preview';
 preview.setAttribute('aria-hidden','true');
 const img = document.createElement('img');
 img.alt = '';
 img.src = 'thumbnails/' + item.id + '.jpg';
 img.loading = 'lazy';
 img.decoding = 'async';
 img.addEventListener('error', () => { img.hidden = true; });
 const check = document.createElement('span');
 check.className = 'variant-check';
 check.textContent = '✓';
 preview.append(img, check);
 const caption = document.createElement('span');
 caption.className = 'variant-caption';
 const code = document.createElement('code');
 code.className = 'variant-code';
 code.textContent = item.code;
 const name = document.createElement('span');
 name.className = 'variant-name';
 name.textContent = item.name + (item.status === 'compatibility' ? ' · 호환형' : '');
 caption.append(code, name);
 if (summary) {
  const detail = document.createElement('span');
  detail.className = 'variant-summary';
  detail.textContent = summary;
  caption.append(detail);
 }
 button.type = 'button';
 button.dataset.typeCode = item.code;
 button.setAttribute('aria-pressed', String(active));
 button.append(preview, caption);
 button.onclick = action;
 return button;
}
