"""All-category ranking, persistent decisions, and extension behavior."""
import copy
import json
import tempfile
import shutil
from pathlib import Path
import skeletons as s
import site_factory as f
from test_campaign_contract import sample
from test_gallery_contract import configure

def run():
    catalog = s.registry()
    assert len(catalog) == 64
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        source = f.ROOT / 'examples/second-property'
        shutil.copytree(source / 'media', base / 'media')
        data = sample(configure(f.read(source / 'project.json'), 3))
        data.update(product='premium', layout='desktop-expanded', features={'splash': False, 'side_motion': False})
        for category in ('premium', 'landscape', 'community'):
            data['section_galleries'][s.CATEGORIES[category][0]] = copy.deepcopy(data['section_galleries']['s-interior'])
        planned = s.plan(data, base)
        for category in s.CATEGORIES:
            if category == 'page-hero':
                continue
            if category in ('header','footer','video','reservation','directions'):
                assert planned['section_skeletons'][category]['id'] == category+'-default'
                checks.append(category+' preserves its default')
                continue
            if category == 'hero':
                assert planned['section_skeletons'][category]['id'] == 'hero-default'
                checks.append('hero defaults to the standard variant')
                continue
            assert not planned['section_skeletons'][category]['id'].endswith('-default'), category
            checks.append(category + ' selects a material-driven variant')
        assert s.plan(planned, base) == planned
        checks.append('saved choices remain stable')
        project = base / 'project.json'
        for old_version in ('3.2', '3.2.16', '3.2.17'):
            saved_project = dict(planned, skill_version=old_version)
            project.write_text(json.dumps(saved_project, ensure_ascii=False))
            reopened, generated = f.expected(project)
            assert reopened['skill_version'] == old_version
            assert reopened['section_skeletons'] == saved_project['section_skeletons']
            assert 'index.html' in generated and 'reserve.html' in generated
            checks.append(f'a v{old_version} project opens and builds with its saved choices')
        previous = copy.deepcopy(planned)
        previous['skill_version'] = '3.2.10'
        previous['section_skeletons']['buildings'] = {'id':'buildings-sidebar', 'reason':'이전 버전에서 저장'}
        assert s.plan(previous, base)['section_skeletons'] == previous['section_skeletons']
        checks.append('v3.2.10 choices and retired building types survive an upgrade')
        manager = copy.deepcopy(planned)
        manager.setdefault('site_chrome', {})['manager_name'] = '현장 관리자'
        assert s.plan(manager, base)['section_skeletons']['footer']['id'] == 'footer-default'
        manager['section_skeletons']['footer'] = {'id':'footer-manager-notice','reason':'관리자 표시 요청','mode':'manual'}
        assert s.plan(manager, base)['section_skeletons']['footer'] == manager['section_skeletons']['footer']
        checks.append('footer manager notice is an explicit selection')
        new = dict(data, skill_version=s.VERSION)
        for layout in ('desktop-expanded', 'mobile-fixed'):
            selections = s.plan(dict(new, layout=layout), base)['section_skeletons']
            assert selections['header']['id'] == 'header-expanded'
            assert selections['hero']['id'] == 'hero-vertical-cards'
        no_cards = dict(new, home_hero={'show_benefit_cards': False})
        assert s.plan(no_cards, base)['section_skeletons']['hero']['id'] == 'hero-default'
        card_preference = {'show_benefit_cards': True}
        assert s.plan(dict(new, home_hero=card_preference), base)['section_skeletons']['hero']['id'] == 'hero-default'
        points = [{'label': str(i), 'headline': '가상의 강점', 'detail': '확인된 장점',
                   'source': next(iter(new['sources']))} for i in range(3)]
        card = dict(new, home_hero=card_preference, selling_points=points)
        assert s.plan(card, base)['section_skeletons']['hero']['id'] == 'hero-vertical-cards'
        manual = {'hero': {'id': 'hero-default', 'reason': '사용자 지정', 'mode': 'manual'}}
        assert s.plan(dict(card, section_skeletons=manual), base)['section_skeletons']['hero'] == manual['hero']
        checks.append('current projects default to expanded header and vertical hero with a no-card override')
        for category in ('premium', 'landscape', 'community', 'interior'):
            short = copy.deepcopy(data)
            for item in short['section_galleries'][s.CATEGORIES[category][0]]['items']:
                item['description'] = '짧은 설명'
            if category == 'community':
                short['presentation'] = {'community_groups': [
                    {'label': '건강', 'items': [0, 1]}, {'label': '생활', 'items': [2]}
                ]}
            long = copy.deepcopy(short)
            for item in long['section_galleries'][s.CATEGORIES[category][0]]['items']:
                item['description'] = '공간별 설명 ' * 40
            assert s.plan(short, base)['section_skeletons'][category]['id'] != s.plan(long, base)['section_skeletons'][category]['id'], category
            checks.append(category + ' adapts to copy length')
        # Adding a non-interior candidate must affect auto selection without editing code.
        with tempfile.TemporaryDirectory() as registry_tmp:
            registry_root = Path(registry_tmp)
            shutil.copytree(s.ROOT / 'assets/skeletons', registry_root / 'assets/skeletons')
            shutil.copytree(s.ROOT / 'assets/templates', registry_root / 'assets/templates')
            folder = registry_root / 'assets/skeletons/faq-test'
            shutil.copytree(registry_root / 'assets/skeletons/faq-reading', folder)
            definition = json.loads((folder / 'definition.json').read_text())
            definition.update(id='faq-test', code='FAQ-TYPE-99', recommendations=[{'metric':'count','min':1,'max':10,'score':100}])
            (folder / 'definition.json').write_text(json.dumps(definition))
            original = s.ROOT
            try:
                s.ROOT = registry_root
                assert s.plan(data, base)['section_skeletons']['faq']['id'] == 'faq-test'
                # A candidate missing the detail-page mapping must never win a common choice.
                del definition['templates']['premium/faq.html/s-faq']
                (folder / 'definition.json').write_text(json.dumps(definition))
                assert s.plan(data, base)['section_skeletons']['faq']['id'] != 'faq-test'
            finally:
                s.ROOT = original
            checks.extend(['new FAQ folder participates in auto selection', 'unsupported detail page excludes candidate'])
        legacy = s.plan(data, base, 'legacy')
        assert all(record['id'] == s.default_id(category) for category, record in legacy['section_skeletons'].items())
        assert s.selected(data, 'event')['id'] == 'event-cards'
        assert catalog['event-default']['status'] == 'deprecated'
        old_event = copy.deepcopy(data)
        old_event.setdefault('section_skeletons', {})['event'] = {'id': 'event-default', 'reason': '이전 버전에서 저장'}
        assert s.selected(old_event, 'event')['id'] == 'event-default'
        assert s.plan(old_event, base)['section_skeletons']['event']['id'] == 'event-default'
        checks.append('explicit legacy mode preserves defaults')
    print(json.dumps({'passed':len(checks),'failed':0,'tests':checks}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    run()
