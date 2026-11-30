/* Editor saves structured settings; styles feed site generation, copy stays sample-only. */
const panel=document.createElement('section');panel.className='editor-panel';panel.setAttribute('aria-label','스켈레톤 편집');
panel.innerHTML = `
 <h2>요소 편집</h2>
 <div class="actions selection-actions">
  <label class="edit-mode"><input id="editing" type="checkbox" checked> 클릭해서 편집</label>
  <button id="select-section" type="button">섹션 전체 선택</button>
  <button id="select-hero-background" type="button" hidden>배경 이미지 선택</button>
 </div>
 <div id="selection">요소를 선택하세요</div>
 <div id="selected-fields" hidden>
  <div class="property-group" id="text-sample-fields">
   <label for="sample-text">미리보기 문구</label><textarea id="sample-text" rows="2"></textarea>
   <p class="notice">문구는 미리보기 예시로 저장됩니다.</p>
  </div>
  <div class="property-group" id="image-sample-fields">
   <label for="sample-image">예시 이미지 교체</label>
   <input id="sample-image" type="file" accept="image/png,image/jpeg,image/webp">
  </div>
  <div class="property-group">
   <div class="pair">
    <div><label for="style-font-size">글자 크기 (px)</label><input id="style-font-size" data-prop="font-size" type="number" min="8" max="120"></div>
    <div><label for="style-align">정렬</label><select id="style-align" data-prop="text-align"><option value="left">왼쪽</option><option value="center">가운데</option><option value="right">오른쪽</option></select></div>
    <div><label for="style-weight">글자 굵기</label><select id="style-weight" data-prop="font-weight"><option>400</option><option>500</option><option>600</option><option>700</option><option>800</option></select></div>
    <div><label for="style-line-height">줄 높이 (배)</label><input id="style-line-height" data-prop="line-height" type="number" step="0.1" min="1" max="3"></div>
   </div>
   <div id="font-size-comparison" class="notice" hidden>
    <p id="font-size-values"></p>
    <button id="reset-font-size" type="button">기본 크기 사용</button>
   </div>
  </div>
  <details class="property-group">
   <summary>간격</summary>
   <div class="pair">
    <div><label for="style-padding-top">위 안쪽 여백</label><input id="style-padding-top" data-prop="padding-top" type="number" min="0" max="200"></div>
    <div><label for="style-padding-bottom">아래 안쪽 여백</label><input id="style-padding-bottom" data-prop="padding-bottom" type="number" min="0" max="200"></div>
    <div><label for="style-padding-left">왼쪽 안쪽 여백</label><input id="style-padding-left" data-prop="padding-left" type="number" min="0" max="200"></div>
    <div><label for="style-padding-right">오른쪽 안쪽 여백</label><input id="style-padding-right" data-prop="padding-right" type="number" min="0" max="200"></div>
    <div><label for="style-margin-top">위 바깥 여백</label><input id="style-margin-top" data-prop="margin-top" type="number" min="0" max="200"></div>
    <div><label for="style-margin-bottom">아래 바깥 여백</label><input id="style-margin-bottom" data-prop="margin-bottom" type="number" min="0" max="200"></div>
    <div><label for="style-gap">항목 간격</label><input id="style-gap" data-prop="gap" type="number" min="0" max="120"></div>
   </div>
  </details>
  <details class="property-group">
   <summary>색상</summary>
   <div class="pair">
    <div><label for="style-text-color">글자색</label><input id="style-text-color" data-prop="color" type="color"></div>
    <div><label for="style-bg-color">배경색</label><input id="style-bg-color" data-prop="background-color" type="color"></div>
   </div>
  </details>
  <details class="property-group">
   <summary>크기·이미지 배치</summary>
   <div class="pair">
    <div><label for="style-width">최대 너비 (px)</label><input id="style-width" data-prop="max-width" type="number" min="40" max="1920"></div>
    <div><label for="style-radius">모서리 (px)</label><input id="style-radius" data-prop="border-radius" type="number" min="0" max="100"></div>
    <div><label for="style-ratio">이미지 비율</label><select id="style-ratio" data-prop="aspect-ratio"><option value="auto">원본</option><option value="1 / 1">1:1</option><option value="16 / 9">16:9</option><option value="16 / 10">16:10</option><option value="4 / 3">4:3</option></select></div>
    <div><label for="style-fit">이미지 맞춤</label><select id="style-fit" data-prop="object-fit"><option value="contain">전체 표시</option><option value="cover">영역 채우기</option></select></div>
   </div>
  </details>
 </div>
 <div class="save-scope"><strong>디자인 저장 대상</strong><p id="edit-save-target"></p></div>
 <div class="actions"><button id="undo-editor" disabled>한 단계 되돌리기</button><button id="reload-editor">저장본 불러오기</button></div>
 <div class="status" id="save-status" role="status">불러오는 중…</div>`;
document.getElementById('edit-settings').append(panel);
const $=id=>document.getElementById(id);let edits=null,rev='',token='',dirty=false,history=[],selected=null,selector=null,request=0,saving=false;
const copy=x=>JSON.parse(JSON.stringify(x));
function status(s){$('save-status').textContent=s;if(workspace==='edit'&&editorKind==='shared')$('toolbar-status').textContent=s.split('\n')[0]}
function flag(){dirty=true;$('save-editor').disabled=videoPending;$('undo-editor').disabled=!history.length;status('저장하지 않은 변경 · '+state.id+' / '+(state.device==='desktop-expanded'?'PC 확장형':'모바일 고정형'))}
function before(){if(!edits||saving)return false;history.push(copy(edits));if(history.length>40)history.shift();return true}
function root(){return frame.contentDocument?.querySelector('[data-skeleton="'+state.id+'"]')}
function editableSections(){
 const primary = root();
 return primary ? [primary] : [];
}
const videoFields = document.createElement('fieldset');
videoFields.id = 'video-fields';
videoFields.hidden = true;
videoFields.innerHTML = `
 <legend>예시 배경 영상</legend>
 <label for="video-url">YouTube · Vimeo URL</label>
 <input id="video-url" type="url" maxlength="2048" placeholder="https://…" spellcheck="false">
 <label for="video-aspect">Vimeo 원본 비율</label>
 <select id="video-aspect">
  <option value="">자동</option><option>16:9</option><option>4:3</option>
  <option>1:1</option><option>9:16</option><option>21:9</option>
 </select>
 <button id="video-apply" type="button">주소 적용</button>
 <label for="video-file">MP4 파일 (20MB 이하)</label>
 <input id="video-file" type="file" accept="video/mp4,.mp4">
 <p id="video-status" role="status"></p>
 <button id="video-reset" type="button">기본 샘플 사용</button>`;
panel.querySelector('h2').after(videoFields);
let videoPending = false;
const videoMarkupCache = new Map();
const videoPreview = new WeakMap();

function applySampleVideo(section, markup) {
 const media = section.querySelector('.video-media');
 if (!media) return;
 if (!videoPreview.has(media)) {
  const initial = media.querySelector('template.video-embed')?.outerHTML ?? media.innerHTML;
  videoPreview.set(media, {initial,current:null});
 }
 const preview = videoPreview.get(media);
 const next = markup ?? null;
 if (preview.current === next) return;
 preview.current = next;
 media.innerHTML = next ?? preview.initial;
 section.dispatchEvent(new section.ownerDocument.defaultView.Event('video-source-changed'));
}

function videoKey(ident, sample) {
 return ident + ':' + JSON.stringify(sample);
}

function syncVideoFields(refresh = false) {
 videoFields.hidden = state.category !== 'video';
 if (videoFields.hidden) return;
 videoFields.disabled = !edits || videoPending || saving;
 const sample = edits?.video_sample;
 $('video-reset').disabled = !sample;
 $('save-editor').disabled = !dirty || videoPending || saving;
 if (!refresh) return;
 $('video-url').value = sample?.url || '';
 $('video-aspect').value = sample?.aspect || '';
 $('video-file').value = '';
 $('video-status').textContent = sample?.name || (sample?.url ? '입력한 주소로 미리보기 중' : '기본 예시 영상');
}

function stageVideo(sample, markup) {
 if (JSON.stringify(sample) === JSON.stringify(edits?.video_sample) || !before()) return;
 if (sample) {
  edits.video_sample = sample;
  videoMarkupCache.set(videoKey(state.id, sample), markup);
 } else delete edits.video_sample;
 apply();
 flag();
 syncVideoFields(true);
}

async function previewVideo(endpoint, body, type) {
 if (videoPending || saving || !edits) return;
 const serial = request;
 videoPending = true;
 syncVideoFields();
 $('video-status').textContent = '영상 확인 중…';
 try {
  const response = await fetch(endpoint, {
   method:'POST', headers:{'Content-Type':type,'X-Editor-Token':token}, body
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  if (request !== serial) return;
  stageVideo(result.sample, result.video_markup);
  syncVideoFields(true);
 } catch (error) {
  if (request === serial) $('video-status').textContent = error.message;
 } finally {
  if (request === serial) {
   videoPending = false;
   syncVideoFields();
  }
 }
}

$('video-apply').onclick = () => {
 const url = $('video-url').value.trim();
 const aspect = $('video-aspect').value;
 const sample = aspect ? {url, aspect} : {url};
 previewVideo('/api/video-source', JSON.stringify({id:state.id, sample}), 'application/json');
};
$('video-url').onkeydown = event => {
 if (event.key === 'Enter') {
  event.preventDefault();
  $('video-apply').click();
 }
};
$('video-file').onchange = event => {
 const file = event.target.files[0];
 event.target.value = '';
 if (!file) return;
 if (!/\.mp4$/i.test(file.name) || !file.size || file.size > 20000000) {
  $('video-status').textContent = '20MB 이하의 MP4 파일을 선택하세요.';
  return;
 }
 const query = new URLSearchParams({id:state.id, name:file.name});
 previewVideo('/api/video-file?' + query, file, 'video/mp4');
};
$('video-reset').onclick = () => stageVideo(undefined, null);
const mapCropButton = document.createElement('button');
mapCropButton.type = 'button';
mapCropButton.hidden = true;
mapCropButton.textContent = '지도 영역 선택';
$('select-hero-background').after(mapCropButton);

const mapCropDialog = document.createElement('dialog');
mapCropDialog.className = 'map-crop-dialog';
mapCropDialog.setAttribute('aria-labelledby', 'map-crop-heading');
mapCropDialog.innerHTML = `
 <form method="dialog">
  <h2 id="map-crop-heading">지도 영역 선택</h2>
  <p>원본에서 지도만 남길 영역을 드래그하거나 아래 비율을 입력하세요.</p>
  <div class="map-crop-stage"><img alt="자르기 전 원본 지도"><div class="map-crop-box" aria-hidden="true"></div></div>
  <div class="map-crop-fields">
   <label>왼쪽 (%) <input type="number" data-crop="x" min="0" max="99" step="0.01" required></label>
   <label>위쪽 (%) <input type="number" data-crop="y" min="0" max="99" step="0.01" required></label>
   <label>너비 (%) <input type="number" data-crop="width" min="1" max="100" step="0.01" required></label>
   <label>높이 (%) <input type="number" data-crop="height" min="1" max="100" step="0.01" required></label>
  </div>
  <p class="map-crop-message" aria-live="polite"></p>
  <div class="actions">
   <button type="button" data-crop-action="reset">원본 전체 사용</button>
   <button type="button" data-crop-action="cancel">취소</button>
   <button type="submit" class="primary">선택 적용</button>
  </div>
 </form>`;
document.body.append(mapCropDialog);

const mapCropStage = mapCropDialog.querySelector('.map-crop-stage');
const mapCropImage = mapCropStage.querySelector('img');
const mapCropBox = mapCropStage.querySelector('.map-crop-box');
const mapCropMessage = mapCropDialog.querySelector('.map-crop-message');
const mapCropFields = [...mapCropDialog.querySelectorAll('[data-crop]')];
const fullMapCrop = {x:0, y:0, width:10000, height:10000};
let mapCropDrag = null;
const mapCropListeners = new WeakMap();

function applyMapCrop(section, crop) {
 if (section.dataset.skeleton !== 'location-map') return;
 const anchor = section.querySelector('.location-map a.pattern-image');
 const image = anchor?.querySelector('img');
 if (!image) return;
 const previous = mapCropListeners.get(image);
 if (previous) image.removeEventListener('load', previous);
 mapCropListeners.delete(image);
 if (!crop) {
  anchor.removeAttribute('data-location-crop');
  for (const name of ['ratio','image-width','left','top']) anchor.style.removeProperty('--map-crop-' + name);
  return;
 }
 const updateRatio = () => {
  const width = image.naturalWidth || Number(image.getAttribute('width'));
  const height = image.naturalHeight || Number(image.getAttribute('height'));
  if (width && height) anchor.style.setProperty('--map-crop-ratio', `${width * crop.width}/${height * crop.height}`);
 };
 anchor.dataset.locationCrop = 'preview';
 anchor.style.setProperty('--map-crop-image-width', 1000000 / crop.width + '%');
 anchor.style.setProperty('--map-crop-left', -crop.x / crop.width * 100 + '%');
 anchor.style.setProperty('--map-crop-top', -crop.y / crop.height * 100 + '%');
 updateRatio();
 mapCropListeners.set(image, updateRatio);
 image.addEventListener('load', updateRatio, {once:true});
}

function cropFromFields() {
 return Object.fromEntries(mapCropFields.map(field => [field.dataset.crop, Math.round(field.valueAsNumber * 100)]));
}
function validMapCrop(crop) {
 return Object.values(crop).every(Number.isInteger) && crop.x >= 0 && crop.y >= 0 &&
  crop.width >= 100 && crop.height >= 100 && crop.x + crop.width <= 10000 && crop.y + crop.height <= 10000;
}
function drawMapCrop(crop) {
 for (const [name, value] of Object.entries({left:crop.x, top:crop.y, width:crop.width, height:crop.height}))
  mapCropBox.style[name] = value / 100 + '%';
}
function setMapCropFields(crop) {
 for (const field of mapCropFields) field.value = crop[field.dataset.crop] / 100;
 drawMapCrop(crop);
 mapCropMessage.textContent = '';
}
function mapPoint(event) {
 const bounds = mapCropImage.getBoundingClientRect();
 const units = (value, origin, length) => Math.round(Math.max(0, Math.min(1, (value - origin) / length)) * 10000);
 return {x:units(event.clientX,bounds.left,bounds.width), y:units(event.clientY,bounds.top,bounds.height)};
}
function dragCrop(event) {
 const end = mapPoint(event);
 return {x:Math.min(mapCropDrag.start.x,end.x), y:Math.min(mapCropDrag.start.y,end.y),
         width:Math.abs(end.x-mapCropDrag.start.x), height:Math.abs(end.y-mapCropDrag.start.y)};
}

mapCropButton.onclick = () => {
 if (!edits || !readySharedFrame() || state.id !== 'location-map') return;
 const source = root()?.querySelector('.location-map img');
 if (!source) return;
 mapCropImage.src = source.src;
 setMapCropFields(edits.map_crop ?? fullMapCrop);
 mapCropDialog.showModal();
};
mapCropStage.onpointerdown = event => {
 if (event.button !== 0 || !mapCropImage.naturalWidth) return;
 mapCropDrag = {pointer:event.pointerId, start:mapPoint(event)};
 mapCropStage.setPointerCapture(event.pointerId);
};
mapCropStage.onpointermove = event => {
 if (mapCropDrag?.pointer === event.pointerId) drawMapCrop(dragCrop(event));
};
mapCropStage.onpointerup = event => {
 if (mapCropDrag?.pointer !== event.pointerId) return;
 const crop = dragCrop(event);
 mapCropDrag = null;
 setMapCropFields(validMapCrop(crop) ? crop : cropFromFields());
};
mapCropStage.onpointercancel = () => {
 mapCropDrag = null;
 drawMapCrop(cropFromFields());
};
mapCropDialog.addEventListener('close', () => { mapCropDrag = null; });
for (const field of mapCropFields) field.oninput = () => {
 const crop = cropFromFields();
 const valid = validMapCrop(crop);
 mapCropMessage.textContent = valid ? '' : '영역을 이미지 안에 두고, 가로와 세로를 각각 1% 이상으로 지정하세요.';
 if (valid) drawMapCrop(crop);
};

function stageMapCrop(crop) {
 if (state.id !== 'location-map' || !edits) return;
 if (JSON.stringify(crop) !== JSON.stringify(edits.map_crop) && before()) {
  if (crop) edits.map_crop = crop;
  else delete edits.map_crop;
  apply();
  flag();
 }
 mapCropDialog.close();
}
mapCropDialog.querySelector('form').onsubmit = event => {
 event.preventDefault();
 const crop = cropFromFields();
 if (!validMapCrop(crop)) {
  mapCropMessage.textContent = '영역을 이미지 안에 두고, 가로와 세로를 각각 1% 이상으로 지정하세요.';
  return;
 }
 stageMapCrop(crop.width === 10000 && crop.height === 10000 ? undefined : crop);
};
mapCropDialog.querySelector('[data-crop-action="reset"]').onclick = () => stageMapCrop(undefined);
mapCropDialog.querySelector('[data-crop-action="cancel"]').onclick = () => mapCropDialog.close();

const carouselType = () => state.id.startsWith('hero-carousel-');
const carouselImageKey = (mode, index) => 'sample:hero-carousel:' + mode + ':' + index;
function heroBackground() {
 if (carouselType()) return root()?.querySelector('[data-hero-slide][data-active] img');
 return ['hero-default','hero-expanded','hero-vertical-cards'].includes(state.id) ? root()?.querySelector('.hero-bg img') : null;
}
function applyCarouselSample(section, content, mode) {
 for (const slide of section.querySelectorAll('[data-hero-slide]')) {
  const index = slide.dataset.heroSlide;
  const replacement = content[carouselImageKey(mode, index)]?.image;
  if (!replacement) continue;
  const image = slide.querySelector('img');
  const source = slide.querySelector('source');
  const thumbnail = section.querySelector('[data-hero-slide-to="' + index + '"] img');
  if (mode === 'mobile-fixed' && source) source.srcset = replacement;
  else image.src = replacement;
  if (thumbnail && mode === 'desktop-expanded') thumbnail.src = replacement;
 }
}
function artworkMode() {
 return state.width === 390 ? 'mobile-fixed' : 'desktop-expanded';
}
function heroBackgroundKey(){return 'sample:hero-background:'+artworkMode()}
function applyHeroBackgroundSample(section, content, mode) {
 const background = section.querySelector('.hero-bg img');
 const replacement = content['sample:hero-background:' + mode]?.image;
 if (!background || !replacement || background.closest('[data-hero-slide]')) return;
 const source = background.closest('picture')?.querySelector('source');
 if (mode === 'mobile-fixed' && source && section.ownerDocument.defaultView.matchMedia(source.media).matches) {
  source.srcset = replacement;
 } else {
  background.src = replacement;
  background.removeAttribute('srcset');
 }
}
function pathFor(n){const r=editableSections().find(section=>section.contains(n));if(n===r)return ':scope';if(n.dataset.editorId)return '@'+n.dataset.editorId;const parts=[];for(let t=n;t&&t!==r;t=t.parentElement){let index=[...t.parentElement.children].filter(x=>x.tagName===t.tagName).indexOf(t)+1;parts.unshift(t.localName+':nth-of-type('+index+')')}return parts.join(' > ')}
function editorQuery(key) {
 if (key.startsWith('@')) return '[data-editor-id="' + CSS.escape(key.slice(1)) + '"]';
 return '[data-preview-legacy-path="' + CSS.escape(key) + '"]';
}
function editorTargets(section, key) {
 if (key === ':scope') return [section];
 const candidates = key.startsWith('sample:')
  ? [...section.querySelectorAll('[data-editor-key]')].filter(node => node.dataset.editorKey === key)
  : [...section.querySelectorAll(editorQuery(key))];
 return candidates.filter(node => !node.closest('[data-preview-retired]'));
}
function find(key) {
 return editableSections().flatMap(section => editorTargets(section, key))[0];
}
function css(data=edits, device=state.device, section=root()) {
 const lines=[];
 const pixels=new Set(['font-size','padding-top','padding-bottom','padding-left','padding-right','margin-top','margin-bottom','gap','border-radius','max-width']);
 const scope='#'+CSS.escape(section.id)+'[data-skeleton="'+CSS.escape(section.dataset.skeleton)+'"]';
 for (const [key, props] of Object.entries(data?.styles[device] || {})) {
  if (!editorTargets(section, key).length) continue;
  const target=key === ':scope' ? scope : scope+' '+editorQuery(key)+':not([data-preview-retired], [data-preview-retired] *)';
  const declarations=Object.entries(props).map(([name,value]) => name+':'+value+(pixels.has(name)?'px':'')+' !important');
  if (declarations.length) lines.push(target+'{'+declarations.join(';')+'}');
 }
 return lines.length ? '@layer skeleton-editor {\n'+lines.join('\n')+'\n}' : '';
}
function applySampleContent(section, content) {
 for (const [key, entry] of Object.entries(content)) {
  const node=editorTargets(section, key)[0];
  if (!node) continue;
  if (entry.text !== undefined) {
   if (node.tagName === 'IMG') continue;
   if ([...node.children].every(child => child.tagName === 'BR')) {
    if (node.matches('p[data-note-owner], p.hero-note, .campaign-event__limits > p, .agency-footer-notices > p')) {
     node.replaceChildren();
     entry.text.split(/\r?\n/).forEach((line, index) => {
      if (index) node.append(node.ownerDocument.createElement('br'));
      node.append(line);
     });
    } else {
     node.textContent=entry.text;
     node.style.whiteSpace='pre-line';
    }
   } else {
    const texts=[...node.childNodes].filter(child => child.nodeType === 3);
    if (texts.length) {
     texts[0].textContent=entry.text;
     texts.slice(1).forEach(child => child.remove());
    }
   }
  }
  if (entry.image && node.tagName === 'IMG') {
   node.src=entry.image;
   node.removeAttribute('srcset');
  }
 }
}
function prepareSampleKeys(section) {
 const counts=new Map();
 for (const node of section.querySelectorAll('*')) {
  if (node.closest('[data-preview-retired]')) continue;
  const image=node.tagName === 'IMG';
  const text=node.dataset.previewOriginalText ?? node.textContent.trim().replace(/\s+/g,' ');
  const canEditText=text && ([...node.children].every(child => child.tagName === 'BR') ||
   [...node.childNodes].some(child => child.nodeType === 3 && child.textContent.trim()));
  if (!image && !canEditText) continue;
  const key=image ? 'image:'+(node.dataset.previewOriginalSrc || node.getAttribute('src')) : 'text:'+node.tagName+':'+text;
  const count=counts.get(key) || 0;
  counts.set(key, count+1);
  node.dataset.editorKey='sample:'+key+':'+count;
 }
}
function apply() {
 if (!edits || !readySharedFrame() || !root()) return;
 const doc = frame.contentDocument;
 let style = doc.getElementById('editor-overrides');
 if (!style) {
  style = doc.createElement('style');
  style.id = 'editor-overrides';
  doc.head.append(style);
 }
 const sections = editableSections();
 const compiled = sections.map(section => css(edits, state.device, section)).join('\n');
 style.textContent = compiled;
 for (const section of sections) {
  applySampleContent(section, edits.content);
  applyMapCrop(section, edits.map_crop);
  applySampleVideo(section, videoMarkupCache.get(videoKey(state.id, edits.video_sample)));
  applyHeroBackgroundSample(section, edits.content, artworkMode());
  applyCarouselSample(section, edits.content, artworkMode());
 }
 mapCropButton.disabled = false;
 $('select-hero-background').disabled = !heroBackground();
 updateFontSizeComparison();
 $('css-code').textContent = catalog.find(x => x.id === state.id).css+'\n/* 저장/편집 디자인 */\n'+compiled;
 setTimeout(() => {
  frameHeight = Math.max(state.category === 'header' ? 680 : 200,
    frame.contentDocument.querySelector('#main')?.getBoundingClientRect().bottom || 0,
    root()?.getBoundingClientRect().bottom || 0);
  sizeFrame();
 }, 60);
}
function updateFontSizeComparison() {
 const comparison = $('font-size-comparison');
 const edited = edits?.styles[state.device][selector]?.['font-size'];
 comparison.hidden = !selected || edited === undefined;
 if (comparison.hidden) return;
 const overrides = frame.contentDocument.getElementById('editor-overrides').sheet;
 overrides.disabled = true;
 const originalSize = frame.contentWindow.getComputedStyle(selected).fontSize;
 overrides.disabled = false;
 $('font-size-values').textContent = layoutName() + ' · 편집값 ' + edited + 'px · 기본값 ' + originalSize;
}
$('reset-font-size').onclick = () => {
 if (!selected || !before()) return;
 const rules = edits.styles[state.device];
 delete rules[selector]['font-size'];
 if (!Object.keys(rules[selector]).length) delete rules[selector];
 apply();
 select(selected);
 flag();
};
function hex(s){const m=s.match(/\d+/g);return m&&m.length>=3?'#'+m.slice(0,3).map(x=>(+x).toString(16).padStart(2,'0')).join(''):'#ffffff'}
function editableText(node){
 return [...node.childNodes].map(child=>child.nodeName==='BR'?'\n':child.nodeType===3?child.textContent:'').join('');
}
function select(n) {
 if (!readySharedFrame() || !edits || !editableSections().some(section => section.contains(n))) return;
 frame.contentDocument.querySelectorAll('[data-editor-selected]').forEach(node => node.removeAttribute('data-editor-selected'));
 selected = n;
 selector = pathFor(n);
 if (!settingsOpen) {
  settingsOpen = true;
  updateChrome();
  if (matchMedia('(max-width: 960px)').matches) $('edit-settings').scrollIntoView({block:'start'});
 }
 n.dataset.editorSelected = 'true';
 const tag = n.localName;
 const label = /^h[1-6]$/.test(tag) ? '제목 ' + tag[1] : tag === 'img' ? '이미지' : tag;
 const description = (n.textContent || n.alt || '').trim().slice(0, 35);
 $('selection').textContent = selector === ':scope' ? '섹션 전체' : [label, description].filter(Boolean).join(' · ');
 $('selected-fields').hidden = false;
 const styles = frame.contentWindow.getComputedStyle(n);
 for (const input of panel.querySelectorAll('[data-prop]')) {
  const property = input.dataset.prop;
  let value = styles.getPropertyValue(property);
  if (input.type === 'color') value = hex(value);
  else if (property === 'line-height') value = Math.round((parseFloat(styles.lineHeight)/parseFloat(styles.fontSize) || 1.5)*10)/10;
  else if (input.type === 'number') value = parseFloat(value) || 0;
  input.value = value;
 }
 const isImage = tag === 'img';
 const isText = !isImage && ([...n.children].every(child => child.tagName === 'BR') ||
   [...n.childNodes].some(child => child.nodeType === 3 && child.textContent.trim()));
 $('text-sample-fields').hidden = !isText;
 $('image-sample-fields').hidden = !isImage;
 $('sample-text').disabled = !isText;
 $('sample-text').value = isText ? editableText(n) : '';
 $('sample-image').disabled = !isImage;
 panel.querySelector('label[for=sample-image]').textContent = n === heroBackground()
  ? (state.width === 390 ? '모바일' : 'PC') + ' 배경 이미지 교체'
  : '예시 이미지 교체';
 updateFontSizeComparison();
}
async function load({reused = false} = {}) {
 mapCropButton.hidden = state.id !== 'location-map';
 mapCropButton.disabled = true;
 $('select-hero-background').hidden = !carouselType() && !['hero-default','hero-expanded','hero-vertical-cards'].includes(state.id);
 $('select-hero-background').disabled = true;
 $('select-hero-background').textContent = carouselType() ? '현재 장면 이미지 선택' : '배경 이미지 선택';
 const serial = ++request;
 frame.contentDocument?.querySelectorAll('[data-editor-selected]').forEach(node => node.removeAttribute('data-editor-selected'));
 edits = null;
 selected = null;
 selector = null;
 dirty = false;
 history = [];
 videoPending = false;
 $('selected-fields').hidden = true;
 $('selection').textContent = '요소를 선택하세요';
 $('save-editor').disabled = true;
 $('undo-editor').disabled = true;
 syncVideoFields(true);
 status('불러오는 중…');
 try {
  const response = await fetch('/api/editor?id=' + encodeURIComponent(state.id));
  const saved = await response.json();
  if (!response.ok) throw Error(saved.error);
  if (serial !== request) return;
  const needsFreshFrame = reused && rev !== saved.revision;
  edits = saved.data;
  rev = saved.revision;
  token = saved.token;
  if (edits.video_sample) videoMarkupCache.set(videoKey(state.id, edits.video_sample), saved.video_markup);
  syncVideoFields(true);
  status('저장본 · v' + saved.version + ' · ' + state.id);
  if (needsFreshFrame) loadSharedFrame();
  else apply();
 } catch (error) {
  if (serial === request) status('저장 서버 연결 실패: ' + error.message);
 }
}
function readySharedFrame(){return frame.contentDocument?.URL===frame.src}
frame.addEventListener('load',()=>{if(!readySharedFrame())return;const doc=frame.contentDocument;editableSections().forEach(prepareSampleKeys);const st=doc.createElement('style');const selectionColor=getComputedStyle(document.documentElement).getPropertyValue('--leadyo-blue').trim();st.textContent='[data-editor-selected]{outline:2px solid '+selectionColor+'!important;outline-offset:3px}';doc.head.append(st);doc.addEventListener('click',e=>{if(!$('editing').checked)return;if(!editableSections().some(section=>section.contains(e.target)))return;if(e.target.closest('.hero-carousel-controls, .video-stage, .community-image-action, .gallery-carousel-controls button, [data-loop-slot="previous"] .source-gallery-link, [data-loop-slot="next"] .source-gallery-link'))return;if(e.target.closest('.community-equal-tabs [role=tab]')){select(e.target.closest('[role=tab]'));return}e.preventDefault();e.stopImmediatePropagation();select(e.target)},true);apply();if(selector){const next=find(selector);if(next)select(next)}});
for(const el of panel.querySelectorAll('[data-prop]'))el.addEventListener('change',()=>{if(!selected||!before())return;const props=edits.styles[state.device][selector]||(edits.styles[state.device][selector]={});props[el.dataset.prop]=el.type==='number'?Number(el.value):el.value;apply();flag()});
$('sample-text').addEventListener('input',()=>{if(!selected||!before())return;edits.content[selected.dataset.editorKey||selector]={text:$('sample-text').value};apply();flag()});
$('sample-image').addEventListener('change',e=>{
 const file=e.target.files[0];e.target.value='';
 if(!file||!selected)return;
 if(file.size>2000000||!['image/png','image/jpeg','image/webp'].includes(file.type)){status('2MB 이하 PNG/JPG/WebP 이미지를 선택하세요.');return}
 const slide=selected.closest('[data-hero-slide]');
 const key=slide ? carouselImageKey(artworkMode(), slide.dataset.heroSlide) : selected===heroBackground()?heroBackgroundKey():selected.dataset.editorKey||selector;
 const serial=request;
 const reader=new FileReader();
 reader.onload=()=>{if(serial!==request||!before())return;edits.content[key]={image:reader.result};apply();flag()};
 reader.readAsDataURL(file);
});
$('select-hero-background').onclick=()=>{
 root()?.querySelector('[data-hero-slide-to][aria-current="true"]')?.click();
 const image = heroBackground();
 if (image) select(image);
};
$('select-section').onclick=()=>{if(root())select(root())};
$('save-editor').onclick=async()=>{if(!edits||saving||videoPending)return;const savingId=state.id;saving=true;panel.querySelectorAll('input,textarea,select,button').forEach(n=>n.disabled=true);status('코드와 스킬에 저장 중…');try{const r=await fetch('/api/editor',{method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':token},body:JSON.stringify({id:savingId,data:edits,revision:rev})});const j=await r.json();if(!r.ok)throw Error(j.error);rev=j.revision;dirty=false;history=[];status('저장 완료 · '+savingId+'\n디자인 코드와 스킬 설정에 반영했습니다.');}catch(e){status('저장 실패: '+e.message)}finally{saving=false;panel.querySelectorAll('input,textarea,select,button').forEach(n=>n.disabled=false);$('save-editor').disabled=!dirty;$('undo-editor').disabled=!history.length;syncVideoFields();if(selected)select(selected)}};
$('undo-editor').onclick=()=>{if(!history.length||videoPending)return;edits=history.pop();frame.src=frame.src;flag();syncVideoFields(true)};
$('reload-editor').onclick=()=>{if(dirty&&!confirm('저장하지 않은 변경을 버리고 불러올까요?'))return;load();frame.src=frame.src};

window.addEventListener('beforeunload', event => {
 if (dirty || saving) { event.preventDefault(); event.returnValue = ''; }
});

const management = $('manage-workspace');
management.innerHTML = `
 <div class="workspace-heading"><div><h1>저장 이력·ZIP</h1><p>저장본을 복원하거나 검증을 거쳐 전체 제작대행 스킬을 ZIP으로 발행합니다.</p></div></div>
 <div class="manager">
  <section>
   <h2>저장 이력·복원</h2>
   <label for="managed-target">대상</label><select id="managed-target"></select>
   <label for="history-list">저장 시점</label><select id="history-list"></select>
   <button id="restore-editor" disabled>선택한 저장 시점 복원</button>
   <button id="reset-editor" disabled>기본값으로 초기화</button>
   <p id="manage-status" class="status" role="status"></p>
  </section>
  <section>
   <h2>검증·ZIP 발행</h2>
   <label for="release-version">발행 버전</label><input id="release-version">
   <button id="publish-editor" class="primary" disabled>검증 후 전체 스킬 ZIP 발행</button>
   <div id="release-status" class="status" role="status"></div>
   <div id="release-list"></div>
  </section>
 </div>`;
let managedId, managedSnapshot, manageSerial = 0, manageBusy = false, releaseTimer;

async function openManagement(id) {
 const target = $('managed-target');
 if (!target.options.length) {
  const common = document.createElement('optgroup');
  common.label = '공통 스켈레톤';
  for (const item of catalog) common.append(new Option(item.code + ' · ' + item.name,item.id));
  const heroes = document.createElement('optgroup');
  heroes.label = '상세 페이지 히어로';
  for (const [page,name] of Object.entries(detailEditor.pages)) {
   if (page !== 'home') heroes.append(new Option(name,'page-hero:' + page));
  }
  const archived = document.createElement('optgroup');
  archived.id = 'archived-history-targets';
  archived.label = '보관 유형의 저장 이력';
  archived.hidden = true;
  target.append(common,heroes,archived);
 }
 await loadManaged(id);
 if (workspace === 'manage') await releases();
}

async function loadManaged(id, message) {
 const serial = ++manageSerial;
 const historyList = $('history-list');
 const target = $('managed-target');
 managedId = id;
 managedSnapshot = null;
 target.value = id;
 historyList.replaceChildren();
 $('restore-editor').disabled = true;
 $('reset-editor').disabled = true;
 $('publish-editor').disabled = true;
 $('manage-status').textContent = '저장 이력 불러오는 중…';
 try {
  const results = await Promise.all(['editor','history'].map(async endpoint => {
   const response = await fetch('/api/' + endpoint + '?id=' + encodeURIComponent(id));
   const result = await response.json();
   if (!response.ok) throw Error(result.error);
   return result;
  }));
  if (serial !== manageSerial) return;
  managedSnapshot = results[0];
  const archived = $('archived-history-targets');
  archived.replaceChildren(...results[1].archived.map(item => new Option(item.code + ' · ' + item.name,item.id)));
  archived.hidden = !archived.children.length;
  target.value = id;
  for (const row of results[1].history) {
   const action = {baseline:'최초 상태',save:'저장',restore:'복원',migration:'기존 값 이관'}[row.action] || row.action;
   historyList.append(new Option(new Date(row.time).toLocaleString() + ' · ' + action,row.id));
  }
  $('restore-editor').disabled = !historyList.options.length;
  const data = managedSnapshot.data;
  $('reset-editor').disabled = !data.video_sample && !Object.keys(data.content).length && !Object.values(data.styles).some(style => Object.keys(style).length);
  $('manage-status').textContent = message || (historyList.options.length ? '복원할 저장 시점을 선택하세요.' : '아직 저장 이력이 없습니다.');
 } catch (error) {
  if (serial === manageSerial) $('manage-status').textContent = '불러오기 실패 · ' + error.message;
 }
}

async function changeManaged(reset) {
 if (!managedSnapshot || manageBusy) return;
 const label = $('managed-target').selectedOptions[0].textContent;
 if (!confirm(label + (reset ? '의 편집값을 초기화할까요? 현재 저장본은 이력에 남습니다.' : '을 선택한 시점으로 복원할까요?'))) return;
 manageBusy = true;
 $('managed-target').disabled = true;
 const id = managedId;
 const {revision,token} = managedSnapshot;
 const data = {schema:1,styles:{'desktop-expanded':{},'mobile-fixed':{}},content:{}};
 try {
  const response = await fetch(reset ? '/api/editor' : '/api/restore', {
   method:'POST', headers:{'Content-Type':'application/json','X-Editor-Token':token},
   body:JSON.stringify(reset ? {id,revision,data} : {id,revision,snapshot:$('history-list').value})
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  if (id === state.id) { load(); loadSharedFrame(); }
  await loadManaged(id,reset ? '초기화 완료' : '복원 완료');
  await releases();
 } catch (error) { $('manage-status').textContent = '저장 실패 · ' + error.message; }
 finally { manageBusy = false; $('managed-target').disabled = false; }
}
$('managed-target').onchange = async event => { await loadManaged(event.target.value); await releases(); };
$('restore-editor').onclick = () => changeManaged(false);
$('reset-editor').onclick = () => changeManaged(true);

async function releases() {
 clearTimeout(releaseTimer);
 try {
  const response = await fetch('/api/releases');
  if (!response.ok) throw Error(response.statusText);
  const result = await response.json();
  if (!$('release-version').value) $('release-version').value = result.next_version;
  $('release-status').textContent = result.job.message || '현재 저장본을 검증해 버전별 ZIP을 발행합니다.';
  $('publish-editor').disabled = !managedSnapshot || result.job.status === 'running';
  $('release-list').replaceChildren(...[...result.releases].reverse().map(row => {
   const link = document.createElement('a');
   link.href = '/api/download?file=' + encodeURIComponent(row.file);
   link.textContent = 'v' + row.version + ' 전체 스킬 ZIP · ' + new Date(row.time).toLocaleString();
   return link;
  }));
  if (result.job.status === 'running') releaseTimer = setTimeout(releases,2000);
 } catch (error) { $('release-status').textContent = '발행 목록을 불러오지 못했습니다 · ' + error.message; }
}

$('publish-editor').onclick = async () => {
 if (!managedSnapshot || manageBusy) return;
 $('publish-editor').disabled = true;
 try {
  const response = await fetch('/api/publish', {
   method:'POST',headers:{'Content-Type':'application/json','X-Editor-Token':managedSnapshot.token},
   body:JSON.stringify({version:$('release-version').value})
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  $('release-version').value = '';
  await releases();
 } catch (error) {
  $('release-status').textContent = '발행 실패 · ' + error.message;
  $('publish-editor').disabled = false;
 }
};
