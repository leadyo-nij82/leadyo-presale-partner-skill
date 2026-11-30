const detailEditor = (() => {
 const pages = {
  home:'공통 홈', overview:'사업개요', location:'입지환경', premium:'프리미엄',
  complex:'단지안내', units:'평형안내', community:'커뮤니티', faq:'FAQ', reserve:'방문예약'
 };
 const sectionNames = {
  'site-header':'헤더', 'site-footer':'푸터',
  's-top':'히어로', 's-page-hero':'상세 페이지 히어로', 's-sales-benefits':'핵심 혜택',
  's-campaign-event':'이벤트', 's-summary':'사업개요', 's-video':'동영상', 's-location':'입지 지도', 's-location-2':'생활권',
  's-transport':'광역 교통계획', 's-premium':'프리미엄 갤러리', 's-smart':'스마트홈',
  's-siteplan':'단지배치', 's-landscape':'조경', 's-building':'동·호수', 's-types':'평형 안내',
  's-type-list':'타입별 세대수', 's-interior':'인테리어', 's-community':'커뮤니티',
  's-faq':'자주 묻는 질문', 'consultation':'방문예약', 'consultation-2':'방문예약', 's-directions':'방문 위치 안내'
 };
 const types = window.PAGE_HERO_TYPES;
 const textFields = {title:'h1', label:'span', description:'p'};
 const devices = {'desktop-expanded':'pc','mobile-fixed':'mobile'};

 const detail = $('detail-workspace');
 detail.innerHTML = `
  <div class="workspace-heading">
   <div><h1 id="detail-heading"></h1><p id="detail-help"></p></div>
   <label id="hero-page-label" hidden>적용 페이지 <select id="hero-page"></select></label>
   <label id="preview-header-label" hidden>헤더 상태
    <select id="preview-header">
     <option value="default">기본 헤더</option>
     <option value="overlay">투명 헤더 · 홈 상단</option>
     <option value="scrolled">흰색 헤더 · 스크롤 후</option>
    </select>
   </label>
  </div>
  <div class="variants" id="hero-types" aria-label="상세 페이지 히어로 유형" hidden></div>
  <div class="stage" id="detail-stage"><div class="frame-shell" id="detail-frame-shell">
   <iframe id="detail-frame" title="페이지 미리보기" allow="autoplay; fullscreen"></iframe>
  </div></div>
  <p class="foot" id="detail-foot"></p>
  <p id="detail-load-status" role="status"></p>`;
 const controls = document.createElement('section');
 controls.className = 'editor-panel detail-controls';
 controls.hidden = true;
 controls.innerHTML = `
  <h2>히어로 설정</h2>
  <p>문구와 이미지는 선택한 페이지의 샘플에 저장됩니다.</p>
  <fieldset id="detail-fields" disabled>
   <label for="detail-title">페이지 제목</label><input id="detail-title" maxlength="120" autocomplete="off">
   <label for="detail-label">영문 라벨</label><input id="detail-label" maxlength="120" autocomplete="off">
   <label for="detail-description">짧은 설명</label><textarea id="detail-description" maxlength="500" autocomplete="off"></textarea>
   <div id="detail-images" hidden>
    <label for="detail-image-pc">PC 배경 이미지</label><input type="file" id="detail-image-pc" accept="image/png,image/jpeg,image/webp"><small id="detail-image-pc-status"></small>
    <label for="detail-image-mobile">모바일 배경 이미지</label><input type="file" id="detail-image-mobile" accept="image/png,image/jpeg,image/webp"><small id="detail-image-mobile-status"></small>
   </div>
  </fieldset>
  <p class="status" id="detail-status" role="status"></p>`;
 $('edit-settings').append(controls);
 const frame = $('detail-frame');
 const stage = $('detail-stage');
 let page = 'home', lastHero = 'overview', lastPreview = 'home', editing = false;
 let data, savedContent, revision, token, defaults, observer;
 let dirty = false, saving = false, request = 0, pendingImages = 0;
 let activeSection;
 const keys = field => 'sample:page-hero:' + field;
 const type = () => data?.content[keys('type')]?.text || types[0].id;
 const status = message => {
  $('detail-status').textContent = message;
  if (workspace === 'edit' && editorKind === 'hero') $('toolbar-status').textContent = message;
 };
 const overlayPreview = () => page === 'home' && state.device === 'desktop-expanded' && $('preview-header').value !== 'default';
 const frameURL = () => page === 'home' ? (overlayPreview() ? 'home-overlay/index.html' : state.device + '-0/index.html')
  : `detail-${page === 'reserve' ? 'basic' : 'premium'}-${state.device}-${type()}/${page}.html`;
 const isActive = () => workspace === 'pages' || (workspace === 'edit' && editorKind === 'hero');
 const allowLeave = () => !saving && (!dirty || confirm('저장하지 않은 상세 페이지 변경을 버릴까요?'));

 function resize() {
  if (detail.hidden) return;
  const height = Math.max(180, Math.ceil(frame.contentDocument?.body?.getBoundingClientRect().height || 600));
  const scale = sizePreview(stage, $('detail-frame-shell'), frame, height);
  if (scale) $('detail-foot').textContent = '표시 배율 ' + scale + '% · 검수용 예시';
 }

 function navigateTo(section) {
  activeSection = section.id;
  $('page-outline').querySelectorAll('[data-jump]').forEach(button => {
   if (button.dataset.jump === section.id) button.setAttribute('aria-current','location');
   else button.removeAttribute('aria-current');
  });
  const offset = frame.getBoundingClientRect().top + section.getBoundingClientRect().top * (frame.getBoundingClientRect().width / frame.offsetWidth);
  window.scrollTo({top: window.scrollY + offset - fixedTopHeight() - 16, behavior:'instant'});
 }

 function outline(doc) {
  const sections = [...doc.querySelectorAll('#site-header,main [id],#site-footer')].filter(node => sectionNames[node.id] && node.getClientRects().length);
  $('page-outline').replaceChildren(...sections.map(section => {
   const row = document.createElement('li');
   const jump = document.createElement('button');
   const info = document.createElement('small');
   const item = catalog.find(item => item.id === section.dataset.skeleton);
   const isHero = section.id === 's-page-hero';
   jump.dataset.jump = section.id;
   const label = page === 'home' && item?.category === 'reservation'
    ? (section.id === 'consultation' ? '상단 방문예약' : '하단 방문예약') : sectionNames[section.id];
   jump.textContent = label;
   jump.onclick = () => navigateTo(section);
   const selectedType = isHero ? types.find(item => item.id === type()) : item;
   if (selectedType) {
    const code = document.createElement('code');
    code.className = 'section-code';
    code.textContent = selectedType.code;
    info.append(code, ' · ', selectedType.name);
   } else {
    info.textContent = '페이지 전용 구성';
   }
   row.append(jump, info);
   if (item || isHero) {
    const edit = document.createElement('button');
    edit.className = 'edit-link';
    edit.textContent = '편집';
    edit.setAttribute('aria-label', label + ' 스켈레톤 편집');
    edit.onclick = () => isHero ? openDetail(page, true) : openShared(item.id, item.category === 'reservation' ? (page === 'reserve' ? 'page' : 'home') : undefined);
    row.append(edit);
   }
   return row;
  }));
  const active = sections.find(section => section.id === activeSection);
  if (active) navigateTo(active);
 }

 async function applySharedSections(doc, mode, isCurrent) {
  const mainSections = page === 'home' ? 'main [data-skeleton]' : '[data-shared-preview]';
  const selector = '#site-header[data-skeleton], #site-footer[data-skeleton], ' + mainSections;
  const requests = new Map();
  await Promise.all([...doc.querySelectorAll(selector)].map(async section => {
   const id = section.dataset.skeleton;
   try {
    if (!requests.has(id)) requests.set(id, fetch('/api/editor?id=' + encodeURIComponent(id)).then(response => {
     if (!response.ok) throw Error(response.statusText);
     return response.json();
    }));
    const {data:saved, video_markup:videoMarkup} = await requests.get(id);
    if (!isCurrent()) return;
    prepareSampleKeys(section);
    applySampleContent(section, saved.content);
    applyMapCrop(section, saved.map_crop);
    applySampleVideo(section, videoMarkup);
    applyCarouselSample(section, saved.content, artworkMode());
    applyHeroBackgroundSample(section, saved.content, artworkMode());
    const style = doc.createElement('style');
    style.textContent = css(saved, mode, section);
    doc.head.append(style);
   } catch (error) {
    if (isCurrent()) $('detail-load-status').textContent = '일부 공통 섹션 저장본을 불러오지 못했습니다.';
   }
  }));
  if (isCurrent()) {
   doc.documentElement.dataset.previewReady = 'true';
   resize();
  }
 }

 function apply() {
  const hero = frame.contentDocument?.getElementById('s-page-hero');
  if (!hero || !defaults || !data) return;
  for (const [field, selector] of Object.entries(textFields)) {
   const element = hero.querySelector(selector);
   const value = data.content[keys(field)]?.text ?? defaults[field];
   element.textContent = value;
   element.hidden = !value;
   if (document.activeElement !== $('detail-' + field)) $('detail-' + field).value = value;
  }
  const picture = hero.querySelector('picture');
  if (picture) {
   picture.querySelector('source').srcset = data.content[keys('mobile-fixed')]?.image || defaults.mobile;
   picture.querySelector('img').src = data.content[keys('desktop-expanded')]?.image || defaults.desktop;
  }
 }

 function updateControls() {
  $('detail-images').hidden = type() !== types[1].id;
  for (const [mode,suffix] of Object.entries(devices)) {
   $('detail-image-' + suffix + '-status').textContent = data?.content[keys(mode)] ? '교체 이미지 적용 중' : '기본 샘플 사용 중';
  }
  $('detail-save').disabled = !dirty || saving || pendingImages > 0;
  $('detail-fields').disabled = !data || saving || !defaults;
 }

 function renderTypes() {
  $('hero-types').replaceChildren(...types.map(item => typeButton(item, item.id === type(), () => {
   if (!data || saving || item.id === type()) return;
   update('type', item.id);
   renderTypes();
   updateChrome();
   loadFrame();
  })));
 }

 function loadFrame() {
  defaults = null;
  observer?.disconnect();
  updateControls();
  $('preview-header-label').hidden = page !== 'home' || editing || state.device !== 'desktop-expanded';
  sizePreview(stage, $('detail-frame-shell'), frame, 600);
  frame.style.visibility = 'hidden';
  frame.src = frameURL();
 }

 function applyHeaderPreview(doc) {
  const header = doc?.querySelector('#site-header[data-preview-hero-surface]');
  if (header) header.classList.toggle('is-hero-top', $('preview-header').value === 'overlay');
 }

 frame.addEventListener('load', async () => {
  const doc = frame.contentDocument;
  if (!isActive() || !doc?.URL.endsWith('/' + frameURL())) return;
  applyHeaderPreview(doc);
  const hero = doc.getElementById('s-page-hero');
  if (hero) {
   defaults = Object.fromEntries(Object.entries(textFields).map(([field,selector]) => [field,hero.querySelector(selector).textContent.trim()]));
   defaults.mobile = hero.querySelector('source')?.getAttribute('srcset');
   defaults.desktop = hero.querySelector('picture img')?.getAttribute('src');
   apply();
  }
  const style = doc.createElement('style');
  style.textContent = 'html,body{min-height:0!important}body{margin:0}.hd:not(.menu-open) .hd-dim{display:none}';
  doc.head.append(style);
  if (editing && hero) {
   for (let node = hero; node !== doc.body; node = node.parentElement) {
    for (const sibling of node.parentElement.children) {
     if (sibling !== node && !sibling.matches('script,style,dialog')) sibling.style.setProperty('display','none','important');
    }
   }
   hero.addEventListener('click', event => {
    const field = Object.entries(textFields).find(([,selector]) => event.target.closest(selector))?.[0];
    if (!field) return;
    settingsOpen = true;
    updateChrome();
    $('detail-' + field).focus();
   });
  } else {
   doc.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const target = new URL(link.href);
    if (target.origin !== location.origin || !target.pathname.endsWith('.html')) return;
    if (target.pathname === new URL(doc.URL).pathname && target.hash) return;
    const name = target.pathname.split('/').pop().replace(/\.html$/, '');
    const next = name === 'index' ? 'home' : name;
    if (!Object.hasOwn(pages,next)) return;
    event.preventDefault();
    openDetail(next, false);
   });
  }
  frame.style.visibility = '';
  observer = new ResizeObserver(resize);
  observer.observe(doc.body);
  updateControls();
  resize();
  if (!editing) {
   const serial = request;
   const isCurrent = () => serial === request && frame.contentDocument === doc && workspace === 'pages';
   outline(doc);
   await applySharedSections(doc,state.device,isCurrent);
   if (isCurrent()) outline(doc);
  }
 });

 function update(field,value,format='text') {
  if (!editing || workspace !== 'edit' || !data || saving) return;
  const key = keys(field);
  const savedEntry = savedContent[key];
  let savedValue = savedEntry?.[format];
  if (format === 'text') {
   savedValue ??= field === 'type' ? types[0].id : defaults?.[field];
   // Match how the browser represents line breaks in the edit controls.
   if (field === 'title' || field === 'label') savedValue = savedValue?.replace(/[\r\n]/g,'');
   if (field === 'description') savedValue = savedValue?.replace(/\r\n?/g,'\n');
  }
  if (value !== savedValue) data.content[key] = {[format]:value};
  else if (savedEntry) data.content[key] = savedEntry;
  else delete data.content[key];
  const wasDirty = dirty;
  dirty = Object.keys(data.content).some(key => data.content[key] !== savedContent[key]);
  if (dirty || wasDirty) status(dirty ? '저장하지 않은 변경' : '저장본');
  updateControls();
 }

 async function open(next, edit, typeId) {
  const serial = ++request;
  page = next;
  editing = edit;
  if (edit) lastHero = next;
  else lastPreview = next;
  frame.style.visibility = 'hidden';
  data = null;
  dirty = false;
  pendingImages = 0;
  defaults = null;
  activeSection = null;
  $('detail-fields').disabled = true;
  $('detail-save').disabled = true;
  controls.hidden = !edit;
  $('hero-page-label').hidden = !edit;
  $('preview-header-label').hidden = next !== 'home' || edit || state.device !== 'desktop-expanded';
  $('hero-types').hidden = !edit;
  $('hero-types').replaceChildren();
  $('hero-page').value = page;
  $('detail-heading').textContent = edit ? '상세 페이지 히어로' : pages[page];
  $('detail-help').textContent = edit ? '페이지와 유형을 고르고 문구와 배경 이미지를 수정하세요.' : '왼쪽 섹션을 선택해 전체 페이지에서 위치를 확인하세요.';
  $('detail-load-status').textContent = '';
  $('page-outline').replaceChildren();
  $('library-areas').querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.page === page)));
  updateChrome();
  if (page === 'home') { loadFrame(); return; }
  status('저장본 불러오는 중…');
  $('detail-load-status').textContent = '불러오는 중…';
  try {
   const response = await fetch('/api/editor?id=page-hero:' + encodeURIComponent(page));
   const result = await response.json();
   if (serial !== request || !isActive()) return;
   if (!response.ok) throw Error(result.error);
   data = result.data;
   savedContent = {...data.content};
   revision = result.revision;
   token = result.token;
   status('저장본');
   $('detail-load-status').textContent = '';
   if (edit) {
    if (typeId && types.some(item => item.id === typeId) && typeId !== type()) update('type', typeId);
    renderTypes();
   }
   updateChrome();
   loadFrame();
  } catch (error) {
   if (serial === request) $('detail-load-status').textContent = '불러오기 실패 · ' + error.message;
  }
 }

 $('preview-header').onchange = () => {
  const url = new URL(frameURL(), location.href).href;
  if (frame.contentDocument?.URL === url) applyHeaderPreview(frame.contentDocument);
  else loadFrame();
 };
 for (const [key, label] of Object.entries(pages)) {
  if (key !== 'home') $('hero-page').append(new Option(label,key));
  if (key === 'overview') {
   const group = document.createElement('p');
   group.className = 'nav-group-label';
   group.textContent = '프리미엄 상세';
   $('library-areas').append(group);
  }
  const button = document.createElement('button');
  button.dataset.page = key;
  button.textContent = label;
  button.onclick = () => openDetail(key, false);
  if (key !== 'home' && key !== 'reserve') button.className = 'nav-child';
  $('library-areas').append(button);
 }
 $('hero-page').onchange = event => {
  openDetail(event.target.value, true);
  event.target.value = page;
 };
 for (const field of Object.keys(textFields)) {
  $('detail-' + field).oninput = event => {
   if (!defaults) return;
   update(field,event.target.value);
   apply();
  };
 }
 for (const [mode,suffix] of Object.entries(devices)) {
  $('detail-image-' + suffix).onchange = async event => {
   const file = event.target.files[0];
   event.target.value = '';
   if (!file || !data || saving) return;
   if (file.size > 1500000 || !['image/png','image/jpeg','image/webp'].includes(file.type)) {
    status('각 파일은 1.5MB 이하 PNG/JPG/WebP를 선택하세요.');
    return;
   }
   const serial = request;
   pendingImages++;
   updateControls();
   try {
    const image = await new Promise((resolve,reject) => {
     const reader = new FileReader();
     reader.onload = () => resolve(reader.result);
     reader.onerror = reject;
     reader.readAsDataURL(file);
    });
    if (serial !== request || !isActive()) return;
    update(mode,image,'image');
    apply();
   } catch (error) { if (serial === request) status('이미지를 읽을 수 없습니다.'); }
   finally { if (serial === request) { pendingImages--; updateControls(); } }
  };
 }
 $('detail-save').onclick = async () => {
  if (!data || !dirty || saving || pendingImages) return;
  saving = true;
  updateControls();
  status('저장 중…');
  try {
   const response = await fetch('/api/editor', {
    method:'POST', headers:{'Content-Type':'application/json','X-Editor-Token':token},
    body:JSON.stringify({id:'page-hero:' + page,data,revision})
   });
   const result = await response.json();
   if (!response.ok) throw Error(result.error);
   revision = result.revision;
   savedContent = {...data.content};
   dirty = false;
   status('저장 완료 · ' + pages[page]);
  } catch (error) { status('저장 실패 · ' + error.message); }
  finally { saving = false; updateControls(); }
 };
 new ResizeObserver(resize).observe(stage);
 window.addEventListener('beforeunload', event => {
  if (isActive() && (dirty || saving)) { event.preventDefault(); event.returnValue = ''; }
 });
 return {
  open, allowLeave, resize, pages,
  refresh: () => { if (data || page === 'home') loadFrame(); },
  current: () => page,
  lastHero: () => lastHero,
  lastPreview: () => lastPreview,
  typeCode: () => types.find(item => item.id === type()).code,
  scope: hero => hero ? '페이지별 설정 · ' + pages[page] + ' · ' + types.find(item => item.id === type()).name : '전체 페이지 · ' + pages[page]
 };
})();
