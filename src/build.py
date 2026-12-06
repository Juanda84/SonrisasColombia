"""Genera el sitio bilingüe estático usando solo la biblioteca estándar de Python.

Precios: se cambian en un solo lugar, PRICES (USD por diente). Se reflejan en la
portada, tratamientos, calculadora, tabla comparativa y preguntas frecuentes.

Contenido pendiente: cualquier texto que empiece por "Aquí pones:" se muestra en
el sitio como un recuadro punteado para que sepas qué reemplazar.
"""
import hashlib
import json
import math
import os
import re
from datetime import date
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parents[1]
SITE = BASE / 'site'
CONTENT = json.loads((BASE / 'src/content.json').read_text(encoding='utf-8'))
PAGES = json.loads((BASE / 'src/pages.json').read_text(encoding='utf-8'))
TEMPLATE = Template((BASE / 'src/page.html').read_text(encoding='utf-8'))

DEFAULT_SITE_URL = 'https://sonrisascolombia.com'
# Número de WhatsApp del consultorio: 57 (Colombia) + celular, sin espacios ni '+'.
# Es el único lugar donde se define; no se puede cambiar con variables de entorno.
WHATSAPP = '573023838387'

url = (os.getenv('PUBLIC_SITE_URL', '') or DEFAULT_SITE_URL).rstrip('/')
parsed = urlparse(url)
if parsed.scheme != 'https' or not parsed.netloc or parsed.query or parsed.fragment:
    raise ValueError('PUBLIC_SITE_URL must be a clean absolute HTTPS URL')
indexable = os.getenv('ENABLE_INDEXING', 'true').lower() == 'true'
gtm_enabled = os.getenv('ENABLE_GTM', 'true').lower() == 'true'
gtm_id = (os.getenv('PUBLIC_GTM_ID', '') or 'GTM-T7NXB3LX').strip() if gtm_enabled else ''
if gtm_id and not re.fullmatch(r'GTM-[A-Z0-9]+', gtm_id):
    raise ValueError('PUBLIC_GTM_ID must be a valid Google Tag Manager container ID')
meta_pixel_enabled = os.getenv('ENABLE_META_PIXEL', 'true').lower() == 'true'
meta_pixel_id = (os.getenv('PUBLIC_META_PIXEL_ID', '') or '4805018319773492').strip() if meta_pixel_enabled else ''
if meta_pixel_id and not re.fullmatch(r'\d{8,20}', meta_pixel_id):
    raise ValueError('PUBLIC_META_PIXEL_ID must be a numeric Meta Pixel ID')
if not re.fullmatch(r'57\d{10}', WHATSAPP):
    raise ValueError('WHATSAPP debe ser 57 seguido de los 10 dígitos del celular')
whatsapp = WHATSAPP

# Valores aproximados de referencia (USD por diente), investigados en nov. 2026.
# Colombia: resina 120–400, porcelana 300–650. Puerto Rico: porcelana 600–900.
# EE. UU.: resina ~800 promedio, porcelana ~1.450 promedio.
# >>> Reemplazar por los precios reales de Sonrisas Colombia. <<<
PRICES = {
    'resin': {'colombia': 180, 'pr': 400, 'us': 800},
    'porcelain': {'colombia': 420, 'pr': 750, 'us': 1450},
}

PLACEHOLDER = 'Aquí pones:'
COP_PER_USD = 3300  # tasa de referencia para mostrar entradas en USD (TRM nov. 2026 ≈ 3.300)
SEASON_HOME_END = '2026-12-31'  # la invitación a viajar en diciembre desaparece al terminar el mes
SEASON_END = '2027-01-12'  # las guías de alumbrados siguen disponibles mientras haya planes vigentes
CITY_PHOTO = {'armenia': 'cocora'}  # foto principal de cada ciudad: /assets/destination-<valor>-*
CREDITS = json.loads((BASE / 'src/photo-credits.json').read_text(encoding='utf-8'))


def save_pct(market):
    pct = min(1 - p['colombia'] / p[market] for p in PRICES.values()) * 100
    return math.floor(pct / 5) * 5


PRICES_UPDATED = '2026-11-26'  # fecha de los precios de referencia (schema dateModified)

TOKENS = {
    'resin': f"{PRICES['resin']['colombia']:,}",
    'porcelain': f"{PRICES['porcelain']['colombia']:,}",
    'saveUs': str(save_pct('us')),
    'savePr': str(save_pct('pr')),
    'prResin': f"{PRICES['resin']['pr']:,}", 'usResin': f"{PRICES['resin']['us']:,}",
    'prPorcelain': f"{PRICES['porcelain']['pr']:,}", 'usPorcelain': f"{PRICES['porcelain']['us']:,}",
    'coPorc8': f"{PRICES['porcelain']['colombia'] * 8:,}", 'prPorc8': f"{PRICES['porcelain']['pr'] * 8:,}",
    'usPorc8': f"{PRICES['porcelain']['us'] * 8:,}",
    'savePorc8Pr': f"{(PRICES['porcelain']['pr'] - PRICES['porcelain']['colombia']) * 8:,}",
}


def fill(value):
    text = str(value)
    for key, token in TOKENS.items():
        text = text.replace('{' + key + '}', token)
    return text


def e(value):
    return escape(fill(value), quote=True)


def lines(value):
    return e(value).replace('\n', '<br>')


def is_ph(value):
    return str(value).startswith(PLACEHOLDER)


def ph(text, kind='block', tag='Contenido pendiente'):
    body = e(text)[len(PLACEHOLDER):].strip()
    return (f'<div class="ph ph--{kind}" role="note"><span class="ph__tag">{e(tag)}</span>'
            f'<p><strong>{e(PLACEHOLDER)}</strong> {body}</p></div>')


def text_or_ph(value, klass, kind='inline'):
    if is_ph(value):
        return ph(value, kind)
    return f'<p class="{klass}">{e(value)}</p>'


WA_ICON = ('<svg class="i-wa" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.1 5.1 0 0 0 1.1 2.7 11.7 11.7 0 0 0 4.5 4c1.7.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.4-.2Z"/></svg>')
CHECK = '<svg class="i-check" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
PIN = '<svg class="i-pin" viewBox="0 0 16 20" aria-hidden="true"><path d="M8 19s6-6.2 6-11A6 6 0 0 0 2 8c0 4.8 6 11 6 11Z" fill="none" stroke="currentColor" stroke-width="1.4"/><circle cx="8" cy="8" r="2.2" fill="currentColor"/></svg>'


def wa_button(label, klass='btn btn--gold', attrs=''):
    return f'<button type="button" class="{klass}" data-wa {attrs}>{WA_ICON}<span>{e(label)}</span></button>'


def picture(base, alt, sizes, *, widths=None, w=720, h=480, fmt_widths=None, lazy=True, klass=''):
    srcset = ', '.join(f'{base}-{x}.avif {x}w' for x in (widths or [w]))
    loading = 'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"'
    return (f'<picture class="{klass}"><source type="image/avif" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="{base}-{fmt_widths or w}.webp" width="{w}" height="{h}" alt="{e(alt)}" {loading}></picture>')


# ---------------------------------------------------------------- secciones

def render_comparison(key, lang, title, *, hero=False):
    if lang == 'es':
        before, after = 'Antes', 'Después'
        label = 'Ajustar la comparación entre antes y después'
        alt_before = 'Ilustración de la sonrisa inicial de una persona ficticia'
        alt_after = 'Ilustración de la misma sonrisa con cambios simulados'
    else:
        before, after = 'Before', 'After'
        label = 'Adjust the before and after comparison'
        alt_before = 'Illustration of a fictional person’s initial smile'
        alt_after = 'Illustration of the same smile with simulated changes'
    prefix = f'/assets/smile-example-{key}'

    def photo(state, alt, first=False):
        loading = 'fetchpriority="high"' if hero and first else 'loading="lazy" decoding="async"'
        return (f'<picture class="cmp__photo cmp__photo--{state}"><source type="image/avif" srcset="{prefix}-{state}.avif">'
                f'<img src="{prefix}-{state}.webp" width="864" height="648" alt="{e(alt)}" {loading}></picture>')

    sweep = ' data-autosweep' if hero else ''
    return f'''<figure class="cmp" data-cmp{sweep} data-before="{e(before)}" data-after="{e(after)}">
      <div class="cmp__stage">
        {photo('after', alt_after, True)}{photo('before', alt_before)}
        <span class="cmp__badge cmp__badge--before" aria-hidden="true">{e(before)}</span>
        <span class="cmp__badge cmp__badge--after" aria-hidden="true">{e(after)}</span>
        <span class="cmp__line" aria-hidden="true"></span>
        <input class="cmp__range" type="range" min="0" max="100" value="50" aria-label="{e(title + '. ' + label)}">
        <span class="cmp__knob" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M9 6l-6 6 6 6M15 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
      </div>
    </figure>'''


def render_showcase(lang, title):
    alt = ('Caso clínico {n}: comparación fotográfica de la sonrisa antes y después del tratamiento'
           if lang == 'es' else
           'Clinical case {n}: photographic comparison of the smile before and after treatment')
    slides = []
    for i in range(1, 7):
        prefix = f'/assets/before-after-{i:02d}'
        active = ' is-active' if i == 1 else ''
        hidden = '' if i == 1 else ' aria-hidden="true"'
        priority = 'fetchpriority="high"' if i == 1 else 'loading="eager" decoding="async"'
        slides.append(
            f'<figure class="showcase__slide{active}" data-showcase-slide{hidden}>'
            f'<picture><source type="image/avif" srcset="{prefix}-480.avif 480w, {prefix}-861.avif 861w" '
            f'sizes="(max-width: 760px) 92vw, 44vw"><img src="{prefix}-861.webp" '
            f'srcset="{prefix}-480.webp 480w, {prefix}-861.webp 861w" sizes="(max-width: 760px) 92vw, 44vw" '
            f'width="861" height="687" alt="{e(alt.format(n=i))}" {priority}></picture></figure>')
    return (f'<div class="showcase" data-showcase aria-label="{e(title)}">'
            f'<div class="showcase__stage">{"".join(slides)}'
            f'<span class="showcase__count" aria-hidden="true"><span data-showcase-current>1</span> / 6</span>'
            f'</div></div>')


def render_hero(d, lang):
    title_lines = ''.join(f'<span class="ln"><span>{e(t)}</span></span>' for t in d['heroTitle'].split('\n'))
    proof = ''.join(f'<li>{CHECK}<span>{e(p)}</span></li>' for p in d['heroProof'])
    cities = ''.join(f'<li><a href="#ciudades" data-city-link="{c["id"]}">{PIN}{e(c["name"])}</a></li>' for c in d['cities'])
    return f'''
<section class="hero" aria-labelledby="hero-title">
  <div class="hero__glow" aria-hidden="true"></div>
  <div class="wrap hero__grid">
    <div class="hero__copy">
      <p class="kicker" data-intro="1">{e(d['heroKicker'])}</p>
      <h1 id="hero-title" class="hero__title">{title_lines}</h1>
      <p class="hero__lead" data-intro="3">{e(d['heroLead'])}</p>
      <div class="hero__ctas" data-intro="4">
        {wa_button(d['cta'], 'btn btn--gold btn--lg')}
        <a class="link link--light" href="#precios">{e(d['heroSecondary'])}</a>
      </div>
      <ul class="hero__proof" data-intro="5">{proof}</ul>
    </div>
    <div class="hero__visual" data-intro="2">
      <div class="frame">
        <div class="frame__head"><span>{e(d['heroVisualTitle'])}</span></div>
        {render_showcase(lang, d['heroVisualTitle'])}
      </div>
    </div>
  </div>
  <div class="wrap cityband" data-intro="6">
    <span class="cityband__label">{e(d['cityStrip'])}</span>
    <ul>{cities}</ul>
    <span class="cityband__note">{e(d['priceNote'])}</span>
  </div>
</section>'''


def render_case(c, sizes, *, klass='case'):
    pic = picture(f'/assets/{c["img"]}', c['alt'], sizes, widths=[480, 857], w=857, h=684)
    return f'<figure class="{klass}" data-reveal>{pic}<figcaption>{e(c["caption"])}</figcaption></figure>'


def render_results(d):
    gallery = ''.join(render_case(c, '(max-width: 760px) 92vw, (max-width: 1080px) 46vw, 31vw') for c in d['cases'])
    return f'''
<section class="sec sec--ivory" id="resultados" aria-labelledby="results-title">
  <div class="wrap">
    <div class="results__head">
      <div class="results__title" data-reveal>
        <p class="results__eyebrow">{e(d['resultsExample'])}</p>
        <h2 id="results-title">{lines(d['resultsTitle'])}</h2>
      </div>
      <div class="results__intro" data-reveal>
        <p class="lead">{e(d['resultsLead'])}</p>
        {wa_button(d['cta'], 'btn btn--ink')}
      </div>
    </div>
    <div class="results__gallery">{gallery}</div>
  </div>
</section>'''


def render_treatments(d):
    tabs, panels = [], []
    for i, t in enumerate(d['treatments']):
        slug = t['id']
        name = e(t['name'])
        tabs.append(f'<button type="button" class="tabs__tab" id="tab-{slug}" data-tab="{slug}">{name}</button>')
        points = ''.join(f'<li>{CHECK}<span>{e(p)}</span></li>' for p in t['points'])
        price = ('' if not t['price'] else ph(t['price'], 'inline') if is_ph(t['price'])
                 else f'<p class="treat__price">{e(t["price"])}</p>')
        image = picture(f'/assets/studio-{slug}', d['treatmentImages'][slug], '(max-width: 760px) 92vw, 50vw',
                        widths=[720, 1200], w=720, h=480, klass='treat__img')
        panels.append(f'''
      <article class="treat" id="{slug}" data-panel="{slug}">
        {image}
        <div class="treat__copy">
          <h3>{name}</h3>
          {price}
          <p class="treat__time">{e(t['time'])}</p>
          <p>{e(t['text'])}</p>
          <ul class="checks">{points}</ul>
          {wa_button(d['cta'], 'btn btn--gold', f'data-wa-treatment="{name}"')}
        </div>
      </article>''')
    head = ''.join(f'<th scope="col">{e(h)}</th>' for h in d['compareHeaders'])
    body = ''.join('<tr><th scope="row">' + e(r[0]) + '</th>' + ''.join(f'<td>{e(c)}</td>' for c in r[1:]) + '</tr>'
                   for r in d['compareRows'])
    return f'''
<section class="sec sec--onyx" id="tratamientos" aria-labelledby="treat-title">
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <h2 id="treat-title">{lines(d['treatmentsTitle'])}</h2>
      <p class="lead">{e(d['treatmentsLead'])}</p>
    </div>
    <div class="tabs" role="tablist" aria-labelledby="treat-title" data-tabs hidden>{''.join(tabs)}</div>
    <div class="treats">{''.join(panels)}</div>
    <details class="compare">
      <summary><span>{e(d['compareTitle'])}</span><span class="plus" aria-hidden="true"></span></summary>
      <div class="compare__scroll" role="region" aria-label="{e(d['compareTitle'])}" tabindex="0">
        <table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>
      </div>
    </details>
  </div>
</section>'''


def render_calculator(d):
    prices = e(json.dumps(PRICES, separators=(',', ':')))
    labels = {
        'resin': d['calcResin'], 'porcelain': d['calcPorcelain'], 'pr': d['calcPR'], 'us': d['calcUS'],
        'home': d['calcHome'], 'pct': d['calcSavingsPct'], 'message': d['calcMessage'], 'invalid': d['calcInvalid'],
    }
    return f'''
<section class="sec sec--stone" id="precios" aria-labelledby="calc-title">
  <div class="wrap calc">
    <div class="calc__copy" data-reveal>
      <h2 id="calc-title">{e(d['calcTitle'])}</h2>
      <p class="lead">{e(d['calcLead'])}</p>
      <form class="calc__form" data-calc data-prices="{prices}" data-labels="{e(json.dumps(labels, ensure_ascii=False))}">
        <fieldset class="seg">
          <legend>{e(d['calcMaterial'])}</legend>
          <label><input type="radio" name="material" value="resin" checked><span>{e(d['calcResin'])}</span></label>
          <label><input type="radio" name="material" value="porcelain"><span>{e(d['calcPorcelain'])}</span></label>
        </fieldset>
        <div class="qty">
          <label for="calc-qty">{e(d['calcQuantity'])}</label>
          <div class="qty__row">
            <button type="button" class="qty__btn" data-step="-1" aria-label="−1">−</button>
            <input id="calc-qty" name="quantity" type="number" inputmode="numeric" min="1" max="28" step="1" value="8" aria-describedby="calc-qty-hint">
            <button type="button" class="qty__btn" data-step="1" aria-label="+1">+</button>
          </div>
          <input class="qty__range" type="range" min="1" max="20" value="8" aria-hidden="true" tabindex="-1">
          <p class="hint" id="calc-qty-hint" data-calc-hint>{e(d['calcQuantityHint'])}</p>
        </div>
        <fieldset class="seg">
          <legend>{e(d['calcMarket'])}</legend>
          <label><input type="radio" name="market" value="pr" checked><span>{e(d['calcPR'])}</span></label>
          <label><input type="radio" name="market" value="us"><span>{e(d['calcUS'])}</span></label>
        </fieldset>
      </form>
    </div>
    <div class="receipt" data-reveal aria-live="polite">
      <div class="receipt__paper">
        <p class="receipt__title">{e(d['calcReceiptTitle'])}<span>USD</span></p>
        <p class="receipt__item" data-r-item>8 × {e(d['calcResin'])}</p>
        <dl>
          <div class="receipt__row receipt__row--home"><dt data-r-home-label></dt><dd data-r-home>—</dd></div>
          <div class="receipt__row"><dt>{e(d['calcColombia'])}</dt><dd data-r-col>—</dd></div>
        </dl>
        <div class="receipt__save">
          <p>{e(d['calcSavings'])}</p>
          <p class="receipt__big" data-r-save>—</p>
          <p class="chip" data-r-pct></p>
        </div>
        <p class="receipt__travel" data-r-travel>{e(d['calcTravel'])}</p>
        <button type="button" class="btn btn--gold btn--block" data-wa data-wa-quote>{WA_ICON}<span>{e(d['calcSend'])}</span></button>
        <p class="fine">{e(d['calcNote'])}</p>
      </div>
    </div>
  </div>
</section>'''


def render_includes(d):
    items = ''.join(f'<li>{CHECK}<div><h3>{e(t)}</h3><p>{e(x)}</p></div></li>' for t, x in d['includes'])
    pending = ''.join(ph(p, 'inline') for p in d['includesPlaceholders'])
    return f'''
<section class="sec sec--ivory" id="incluye" aria-labelledby="inc-title">
  <div class="wrap includes">
    <div class="sec__head sec__head--stack" data-reveal>
      <h2 id="inc-title">{lines(d['includesTitle'])}</h2>
      <p class="lead">{e(d['includesLead'])}</p>
      {wa_button(d['cta'], 'btn btn--ink')}
    </div>
    <div>
      <ul class="includes__list" data-reveal>{items}</ul>
      {f'<div class="includes__pending">{pending}</div>' if pending else ''}
    </div>
  </div>
</section>'''


def render_steps(d, to='Colombia'):
    steps = ''.join(f'<li data-reveal><span class="step__n">{i}</span><h3>{e(t)}</h3><p>{e(x)}</p></li>'
                    for i, (t, x) in enumerate(d['steps'], 1))
    plane = '<path fill="currentColor" d="M21 12c0-.6-.5-1-1-1h-5.5L9.6 3.2a.5.5 0 0 0-.4-.2H7.8l2.4 8H5.1L3.4 9H2l1 3-1 3h1.4l1.7-2h5.1l-2.4 8h1.4c.2 0 .3-.1.4-.2l4.9-7.8H20c.5 0 1-.4 1-1Z"/>'
    return f'''
<section class="sec sec--onyx steps" id="como-funciona" aria-labelledby="steps-title">
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <h2 id="steps-title">{lines(d['stepsTitle'])}</h2>
      <p class="lead">{e(d['travelNote'])}</p>
    </div>
    <div class="route" data-route aria-hidden="true">
      <svg viewBox="0 0 1200 220" preserveAspectRatio="none">
        <path class="route__track" d="M40 190 C 300 -30, 900 -30, 1160 190"/>
        <path class="route__line" pathLength="1" d="M40 190 C 300 -30, 900 -30, 1160 190"/>
      </svg>
      <span class="route__dot route__dot--from"></span><span class="route__dot route__dot--to"></span><span class="route__plane"><svg viewBox="0 0 24 24">{plane}</svg></span>
      <span class="route__end route__end--from">{PIN}{e(d['stepsRouteFrom'])}</span>
      <span class="route__end route__end--to">{PIN}<span data-route-city>{e(to)}</span></span>
    </div>
    <ol class="steps__list">{steps}</ol>
    <div class="steps__cta">{wa_button(d['cta'], 'btn btn--gold btn--lg')}</div>
  </div>
</section>'''


def render_cities(d, P=None, prefix='/'):
    rows, media = [], []

    def city_link(c):
        if not P:
            return ''
        href = prefix + P['cities'][c['id']]['slug'] + '/'
        return f'<a class="link city__more" href="{href}">{e(d["cityPageLink"]).replace("{city}", e(c["name"]))}</a>'

    for i, c in enumerate(d['cities']):
        pick = e(d['citiesPick']).replace('{city}', e(c['name']))
        address = '' if not c['address'] else ph(c['address'], 'inline') if is_ph(c['address']) else f'<p>{e(c["address"])}</p>'
        rows.append(f'''
        <li class="city" data-city="{c['id']}" data-city-name="{e(c['name'])}">
          <button type="button" class="city__head" aria-pressed="false" data-city-pick>
            <span class="city__name">{e(c['name'])}</span><span class="city__go">{e(pick)}</span>
          </button>
          <div class="city__body"><div class="city__inner"><div class="city__pad"><p>{e(c['note'])}</p>{address}{city_link(c)}</div></div></div>
        </li>''')
        if c['photo']:
            inner = ph(c['photo'], 'media')
        else:
            src = CITY_PHOTO.get(c['id'], c['id'])
            inner = picture(f'/assets/destination-{src}', d['cityAlts'][c['id']], '(max-width: 760px) 92vw, 44vw',
                            widths=[480, 840], w=840, h=560, klass='city__img')
        media.append(f'<div class="cities__media-item" data-city-media="{c["id"]}">{inner}</div>')
    return f'''
<section class="sec sec--ivory" id="ciudades" aria-labelledby="cities-title">
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <h2 id="cities-title">{lines(d['citiesTitle'])}</h2>
      <p class="lead">{e(d['citiesLead'])}</p>
    </div>
    <div class="cities">
      <ul class="cities__list">{''.join(rows)}</ul>
      <div class="cities__media">{''.join(media)}</div>
    </div>
  </div>
</section>'''


def render_team(d):
    kath, van = d['doctors']

    def mosaic(prefix, alts):
        photos = []
        for angle, alt in zip(('feature', 'clinic', 'profile'), alts):
            widths = [420, 720] if angle == 'feature' else [420]
            photos.append(picture(f'/assets/{prefix}-{angle}', alt, '(max-width: 760px) 86vw, 30vw',
                                  widths=widths, w=420, h=560, klass=f'team__ph team__ph--{angle}'))
        return f'<div class="team__mosaic">{"".join(photos)}</div>'

    def profile(doc):
        bio = doc.get('bio') or [doc['text']]
        paragraphs = ''.join(f'<p>{e(paragraph)}</p>' for paragraph in bio)
        credentials = doc.get('credentials', '')
        credentials_html = ''
        if credentials:
            credentials_html = ph(credentials, 'inline') if is_ph(credentials) else f'<p class="doc__cred">{e(credentials)}</p>'
        return f'''<div class="doc">
          <p class="doc__role">{e(doc['role'])}</p>
          <h3>{e(d['doctorPrefix'])} {e(doc['name'])}</h3>
          <div class="doc__bio">{paragraphs}</div>{credentials_html}
        </div>'''
    return f'''
<section class="sec sec--stone" id="doctoras" aria-labelledby="team-title">
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <h2 id="team-title">{lines(d['teamTitle'])}</h2>
      <p class="lead">{e(d['teamLead'])}</p>
    </div>
    <div class="team">
      <article class="team__card team__card--k" data-reveal>
        {mosaic('katherine', d['portraitAlts'])}
        {profile(kath)}
      </article>
      <article class="team__card team__card--v" data-reveal>
        {mosaic('vanessa', d['vanessaPortraitAlts'])}
        {profile(van)}
      </article>
    </div>
    <div class="team__cta">{wa_button(d['cta'], 'btn btn--ink')}</div>
  </div>
</section>'''


def render_faq(d, title=None, faqs=None):
    title = title or d['faqTitle']
    items = ''.join(f'<details class="faq__item"><summary><span>{e(q)}</span><span class="plus" aria-hidden="true"></span></summary><div class="faq__a"><p>{e(a)}</p></div></details>'
                    for q, a in (faqs or d['faqs']))
    return f'''
<section class="sec sec--ivory" id="preguntas" aria-labelledby="faq-title">
  <div class="wrap faq">
    <div data-reveal><h2 id="faq-title">{lines(title)}</h2>{wa_button(d['cta'], 'btn btn--ink')}</div>
    <div class="faq__list">{items}</div>
  </div>
</section>'''


TIP_ICONS = ["<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4\"/></svg>", "<svg viewBox=\"0 0 24 24\"><path d=\"M13 2 4 14h7l-1 8 9-12h-7z\"/><path d=\"M3 3l18 18\"/></svg>", "<svg viewBox=\"0 0 24 24\"><rect x=\"7\" y=\"2\" width=\"10\" height=\"20\" rx=\"2\"/><path d=\"M11 18h2\"/></svg>", "<svg viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M5.6 5.6l12.8 12.8\"/></svg>"]


def render_closing(d):
    cards = ''.join(f'''
      <li class="shot" data-reveal>
        <figure>
          <div class="shot__img">
            <picture><source type="image/avif" srcset="/assets/foto-guia-{g['id']}-360.avif 360w, /assets/foto-guia-{g['id']}-640.avif 640w" sizes="(max-width: 760px) 44vw, 18vw">
            <img src="/assets/foto-guia-{g['id']}-640.webp" width="640" height="640" alt="{e(d['photoExample'])}: {e(g['title'])}" loading="lazy" decoding="async"></picture>
            <span class="shot__n" aria-hidden="true">{i}</span>
          </div>
          <figcaption><h3>{e(g['title'])}</h3><p>{e(g['text'])}</p></figcaption>
        </figure>
      </li>''' for i, g in enumerate(d['photoGuide'], 1))
    tips = ''.join(f'<li><span class="tip__icon" aria-hidden="true">{icon}</span>{e(t)}</li>'
                   for icon, t in zip(TIP_ICONS, d['photoTips']))
    return f'''
<section class="closing" id="contacto" aria-labelledby="closing-title">
  <div class="wrap">
    <div class="closing__head" data-reveal>
      <h2 id="closing-title">{lines(d['closingTitle'])}</h2>
      <p class="lead">{e(d['closingLead'])}</p>
    </div>
    <ol class="shots">{cards}</ol>
    <div class="photo-foot">
      <div class="tips" data-reveal>
        <h3>{e(d['photoTipsTitle'])}</h3>
        <ul>{tips}</ul>
      </div>
      <div class="photo-cta" data-reveal>
        <h3>{e(d['photoCtaTitle'])}</h3>
        <p>{e(d['photoCtaText'])}</p>
        {wa_button(d['photoCta'], 'btn btn--gold btn--lg btn--block', 'data-wa-photos')}
      </div>
    </div>
  </div>
</section>'''


# ---------------------------------------------------------------- página

SECTIONS = ['resultados', 'precios', 'como-funciona', 'ciudades', 'doctoras', 'preguntas']
OG_LOCALE = {'es': 'es_PR', 'en': 'en_US'}


def ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>'


def faq_schema(faqs):
    return {'@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': fill(q), 'acceptedAnswer': {'@type': 'Answer', 'text': fill(a)}} for q, a in faqs]}


def org_schema(d, home):
    offers = []
    for key, label in (('resin', d['treatments'][0]['name']), ('porcelain', d['treatments'][1]['name'])):
        offers.append({'@type': 'Offer', 'name': label, 'priceCurrency': 'USD', 'price': PRICES[key]['colombia'],
                       'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': PRICES[key]['colombia'],
                                              'priceCurrency': 'USD', 'unitText': 'tooth', 'minPrice': PRICES[key]['colombia']},
                       'availability': 'https://schema.org/InStock', 'url': url + home + '#precios'})
    return {
        '@type': 'Dentist', '@id': url + '/#org', 'name': 'Sonrisas Colombia', 'url': url + '/',
        'logo': url + '/assets/logo-onix.webp', 'image': url + '/assets/og-image.jpg',
        'description': fill(d['description']), 'telephone': '+' + whatsapp, 'priceRange': '$$',
        'currenciesAccepted': 'USD', 'paymentAccepted': 'USD', 'availableLanguage': ['es', 'en'],
        'areaServed': [{'@type': 'Country', 'name': 'Puerto Rico'}, {'@type': 'Country', 'name': 'United States'}],
        'address': [{'@type': 'PostalAddress', 'addressLocality': c['name'], 'addressCountry': 'CO'} for c in d['cities']],
        'contactPoint': {'@type': 'ContactPoint', 'telephone': '+' + whatsapp, 'contactType': 'customer service',
                         'availableLanguage': ['Spanish', 'English']},
        'makesOffer': offers,
        'employee': [{'@type': 'Person', 'name': doc['name'], 'jobTitle': doc['role'], 'worksFor': {'@id': url + '/#org'}}
                     for doc in d['doctors']],
    }


def page_graph(d, lang, path, title, description, *, faqs=None, crumbs=None, extra=()):
    graph = [
        org_schema(d, '/' if lang == 'es' else '/en/'),
        {'@type': 'WebSite', '@id': url + '/#website', 'url': url + '/', 'name': 'Sonrisas Colombia',
         'inLanguage': ['es-PR', 'en-US'], 'publisher': {'@id': url + '/#org'}},
        {'@type': 'WebPage', '@id': url + path + '#page', 'url': url + path, 'name': fill(title),
         'description': fill(description), 'inLanguage': d['locale'], 'isPartOf': {'@id': url + '/#website'},
         'about': {'@id': url + '/#org'}, 'dateModified': PRICES_UPDATED,
         'primaryImageOfPage': url + '/assets/og-image.jpg'},
    ]
    if faqs:
        graph.append(faq_schema(faqs))
    if crumbs:
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': name, 'item': url + href} for i, (name, href) in enumerate(crumbs, 1)]})
    graph.extend(extra)
    return {'@context': 'https://schema.org', '@graph': graph}


def howto_schema(d):
    return {'@type': 'HowTo', 'name': fill(d['closingTitle']).replace('\n', ' '), 'description': fill(d['closingLead']),
            'totalTime': 'PT2M', 'tool': [{'@type': 'HowToTool', 'name': 'Smartphone'}],
            'step': [{'@type': 'HowToStep', 'position': i, 'name': g['title'], 'text': g['text'],
                      'image': f"{url}/assets/foto-guia-{g['id']}-640.webp"} for i, g in enumerate(d['photoGuide'], 1)]}


def breadcrumbs_html(P, crumbs):
    items = []
    for i, (name, href) in enumerate(crumbs):
        last = i == len(crumbs) - 1
        items.append(f'<li><span aria-current="page">{e(name)}</span></li>' if last else f'<li><a href="{href}">{e(name)}</a></li>')
    return f'<nav class="crumbs" aria-label="{e(P["breadcrumbLabel"])}"><ol>{"".join(items)}</ol></nav>'


def price_chips(d, P):
    return ('<ul class="chips">'
            f'<li><span>{e(d["calcResin"])}</span><strong>USD {TOKENS["resin"]}</strong><small>{e(P["perTooth"])}</small></li>'
            f'<li><span>{e(d["calcPorcelain"])}</span><strong>USD {TOKENS["porcelain"]}</strong><small>{e(P["perTooth"])}</small></li>'
            '</ul>')


def page_hero(d, P, crumbs, h1, lead, media='', extra=''):
    title_lines = ''.join(f'<span class="ln"><span>{e(t)}</span></span>' for t in fill(h1).split('\n'))
    return f'''
<section class="hero hero--page" aria-labelledby="hero-title">
  <div class="hero__glow" aria-hidden="true"></div>
  <div class="wrap hero__grid">
    <div class="hero__copy">
      {breadcrumbs_html(P, crumbs)}
      <h1 id="hero-title" class="hero__title hero__title--page">{title_lines}</h1>
      <p class="hero__lead" data-intro="3">{e(lead)}</p>
      <div class="hero__ctas" data-intro="4">{wa_button(d['cta'], 'btn btn--gold btn--lg')}</div>
      <div data-intro="5">{price_chips(d, P)}{extra}</div>
    </div>
    <div class="hero__visual" data-intro="2">{media}</div>
  </div>
</section>'''


def city_media(d, cid):
    src = CITY_PHOTO.get(cid, cid)
    return picture(f'/assets/destination-{src}', d['cityAlts'][cid], '(max-width: 1080px) 92vw, 46vw',
                   widths=[480, 840], w=840, h=560, lazy=False, klass='page-photo')


def render_why(title, items):
    lis = ''.join(f'<li>{CHECK}<div><h3>{e(t)}</h3><p>{e(x)}</p></div></li>' for t, x in items)
    return f'''
<section class="sec sec--ivory" aria-labelledby="why-title">
  <div class="wrap includes">
    <div class="sec__head sec__head--stack" data-reveal><h2 id="why-title">{e(title)}</h2></div>
    <ul class="includes__list" data-reveal>{lis}</ul>
  </div>
</section>'''


def render_places(P, city_id, city_name):
    cards = []
    for place in P['cities'][city_id].get('places', []):
        key = 'place-' + place['photo']
        credit = CREDITS.get(key, {})
        img = picture(f'/assets/{key}', place['name'], '(max-width: 760px) 92vw, (max-width: 1080px) 46vw, 24vw',
                      widths=[480, 840], w=840, h=560, klass='place__img')
        by = ''
        if credit:
            by = (f'<p class="place__credit">{e(P["photoBy"])} <a href="{e(credit["source"])}" rel="noopener" target="_blank">'
                  f'{e(credit["author"])}</a>, <a href="{e(credit["licenseUrl"])}" rel="noopener license" target="_blank">{e(credit["license"])}</a></p>')
        cop = place.get('cop')
        facts = ''
        if cop is not None:
            if cop == 0:
                cost = f'<strong>{e(P["free"])}</strong>'
            else:
                usd = max(1, round(cop / COP_PER_USD))
                cop_txt = f'{cop:,}'.replace(',', '.') if P is PAGES['es'] else f'{cop:,}'
                cost = f'<strong>{e(P["fromLabel"])} COP {cop_txt}</strong> <span class="place__usd">≈ USD {usd}</span>'
            if place.get('costNote'):
                cost += f'<small>{e(place["costNote"])}</small>'
            facts = (f'<dl class="place__facts"><div><dt>{e(P["factEntry"])}</dt><dd>{cost}</dd></div>'
                     f'<div><dt>{e(P["factWhere"])}</dt><dd>{e(place["where"])}</dd></div>'
                     f'<div><dt>{e(P["factTime"])}</dt><dd>{e(place["time"])}</dd></div></dl>')
        cards.append(f'<li class="place" data-reveal><figure>{img}<figcaption><h3>{e(place["name"])}</h3>'
                     f'<p>{e(place["text"])}</p>{facts}{by}</figcaption></figure></li>')
    if not cards:
        return ''
    return f'''
<section class="sec sec--stone" aria-labelledby="places-title">
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <h2 id="places-title">{e(P['placesTitle'].replace('{city}', city_name))}</h2>
      <p class="lead">{e(P['placesLead'])}</p>
    </div>
    <ul class="places">{''.join(cards)}</ul>
    <p class="fine places__note">{e(P['placesNote'].replace('{rate}', f"{COP_PER_USD:,}".replace(',', '.') if P is PAGES['es'] else f"{COP_PER_USD:,}"))}</p>
  </div>
</section>'''


def season_on(end=SEASON_END):
    return date.today().isoformat() <= end


def lights():
    dots = ''.join(f'<i style="--x:{(i * 37) % 100}%;--y:{(i * 53) % 100}%;--d:{(i % 7) * 0.45:.2f}s;--s:{2 + i % 3}px"></i>' for i in range(18))
    return f'<div class="xmas__lights" aria-hidden="true">{dots}</div>'


def xmas_city_picker(d, P, home, current=''):
    X = P['xmas']
    options = []
    for city in d['cities']:
        label = X['seeCity'].replace('{city}', city['name'])
        if city['id'] == current:
            options.append(f'<li><span aria-current="page">{e(label)}<small>{e(X["currentCity"])}</small></span></li>')
        else:
            href = f'{home}{P["cities"][city["id"]]["slug"]}/#navidad'
            options.append(f'<li><a href="{href}">{e(label)}</a></li>')
    return (f'<details class="xmas-picker"><summary>{e(X["pickerLabel"])}</summary>'
            f'<div class="xmas-picker__panel"><p>{e(X["pickerHint"])}</p><ul>{"".join(options)}</ul></div></details>')


def render_xmas_home(d, P, home):
    if not season_on(SEASON_HOME_END):
        return ''
    X = P['xmas']
    title = lines(X['homeTitle'])
    return f'''
<section class="xmas xmas--home" id="navidad" aria-labelledby="xmas-title" data-season-end="{SEASON_HOME_END}">
  {lights()}
  <div class="wrap xmas__in">
    <div class="xmas__copy" data-reveal>
      <p class="kicker">{e(X['kicker'])}</p>
      <h2 id="xmas-title">{title}</h2>
      <p class="lead">{e(X['homeLead'])}</p>
    </div>
    <div class="xmas__actions" data-reveal>
      {xmas_city_picker(d, P, home)}
      {wa_button(X['cta'], 'btn btn--line', f'data-wa-text="{e(X["message"])}"')}
      <p class="xmas__tip">{e(X['homeTip'])}</p>
    </div>
  </div>
</section>'''


def xmas_gallery(P, X, city_id, city_name):
    shots = []
    for ph in X.get('photos', {}).get(city_id, []):
        key = 'xmas-' + ph['photo']
        credit = CREDITS.get(key, {})
        img = picture(f'/assets/{key}', ph['caption'], '(max-width: 760px) 92vw, (max-width: 1080px) 46vw, 30vw',
                      widths=[480, 840], w=840, h=560, klass='xgal__img')
        by = ''
        if credit:
            by = (f'<span class="xgal__credit">{e(P["photoBy"])} <a href="{e(credit["source"])}" rel="noopener" target="_blank">'
                  f'{e(credit["author"])}</a>, <a href="{e(credit["licenseUrl"])}" rel="noopener license" target="_blank">{e(credit["license"])}</a></span>')
        shots.append(f'<li class="xgal__item"><figure>{img}<figcaption><strong>{e(ph["caption"])}</strong>'
                     f'<span class="xgal__when">{e(ph["when"])}</span>{by}</figcaption></figure></li>')
    if not shots:
        return ''
    return (f'<div class="xgal" data-reveal><div class="xgal__head"><h3>{e(X["galleryTitle"].replace("{city}", city_name))}</h3>'
            f'<p>{e(X["galleryNote"])}</p></div><ul class="xgal__grid">{"".join(shots)}</ul></div>')


def render_xmas_city(d, P, home, city_id, city_name):
    if not season_on():
        return ''
    X = P['xmas']
    items = ''.join(f'<li><h3>{e(n)}</h3><p class="xmas__when">{e(w)}</p><p>{e(t)}</p></li>' for n, w, t in X['cities'].get(city_id, []))
    if not items:
        return ''
    return f'''
<section class="xmas xmas--city" id="navidad" aria-labelledby="xmas-title" data-season-end="{SEASON_END}">
  {lights()}
  <div class="wrap">
    <div class="sec__head" data-reveal>
      <div><p class="kicker">{e(X['kicker'])}</p><h2 id="xmas-title">{e(X['cityTitle'].replace('{city}', city_name))}</h2></div>
      <p class="lead">{e(X['cityLead'])}</p>
    </div>
    <div class="xmas__switcher" data-reveal>{xmas_city_picker(d, P, home, city_id)}</div>
    <ul class="xmas__list" data-reveal>{items}</ul>
    {xmas_gallery(P, X, city_id, city_name)}
    <div class="xmas__foot">
      {wa_button(X['cta'], 'btn btn--gold btn--lg', f'data-wa-text="{e(X["message"])}"')}
      <p class="fine">{e(X['note'])}</p>
    </div>
  </div>
</section>'''


def render_travel(d, P, lang, city_id):
    prefix = '/' if lang == 'es' else '/en/'
    others = ''.join(
        f'<li><a class="link" href="{prefix}{P["cities"][c["id"]]["slug"]}/">{e(P["seeCity"]).replace("{city}", e(c["name"]))}</a></li>'
        for c in d['cities'] if c['id'] != city_id)
    city = P['cities'][city_id]
    return f'''
<section class="sec sec--ivory" aria-labelledby="travel-title">
  <div class="wrap travel">
    <div data-reveal><h2 id="travel-title">{e(P['travelTitle'])}</h2><p class="lead">{e(city['travel'])}</p></div>
    <div class="travel__more" data-reveal>
      <h3>{e(P['otherCitiesTitle'])}</h3><ul>{others}</ul>
      <a class="link" href="{prefix}{P['pricePage']['slug']}/">{e(P['seePrices'])}</a>
    </div>
  </div>
</section>'''


def render_price_table(d, P):
    pp = P['pricePage']
    head = ''.join(f'<th scope="col">{e(h)}</th>' for h in pp['tableHeaders'])
    rows = []
    for label, key, n in ((pp['tableRowResin'], 'resin', 1), (pp['tableRowPorcelain'], 'porcelain', 1),
                          (pp['tableRowResin8'], 'resin', 8), (pp['tableRowPorcelain8'], 'porcelain', 8)):
        cells = ''.join(f'<td>USD {PRICES[key][m] * n:,}</td>' for m in ('colombia', 'pr', 'us'))
        rows.append(f'<tr><th scope="row">{e(label)}</th>{cells}</tr>')
    factors = ''.join(f'<li><h3>{e(t)}</h3><p>{e(x)}</p></li>' for t, x in pp['factors'])
    tips = ''.join(f'<li>{CHECK}<span>{e(t)}</span></li>' for t in pp['tips'])
    return f'''
<section class="sec sec--ivory" id="tabla" aria-labelledby="table-title">
  <div class="wrap">
    <h2 id="table-title" class="table-title" data-reveal>{e(pp['tableTitle'])}</h2>
    <div class="price-table" role="region" aria-labelledby="table-title" tabindex="0">
      <table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>
    </div>
    <p class="fine table-note">{e(pp['tableNote'])}</p>
    <div class="guide-cols">
      <div data-reveal><h2>{e(pp['factorsTitle'])}</h2><ul class="factors">{factors}</ul></div>
      <div data-reveal><h2>{e(pp['tipsTitle'])}</h2><ul class="checks checks--lg">{tips}</ul></div>
    </div>
  </div>
</section>'''


def footer_extra(d, P, lang):
    prefix = '/' if lang == 'es' else '/en/'
    cities = ''.join(f'<a href="{prefix}{P["cities"][c["id"]]["slug"]}/">{e(P["seeCity"]).replace("{city}", e(c["name"]))}</a>'
                     for c in d['cities'])
    phone = f'+{whatsapp[:2]} {whatsapp[2:5]} {whatsapp[5:8]} {whatsapp[8:]}'
    return f'''
  <div class="wrap ftr__cols">
    <div><h2 class="ftr__h">{e(d['phoneLabel'])}</h2><a class="ftr__phone" href="tel:+{whatsapp}">{phone}</a></div>
    <div><h2 class="ftr__h">{e(P['footerCities'])}</h2><nav class="ftr__list">{cities}</nav></div>
    <div><h2 class="ftr__h">{e(P['footerGuides'])}</h2><nav class="ftr__list"><a href="{prefix}{P['pricePage']['slug']}/">{e(fill(P['pricePage']['h1']).replace(chr(10), ' '))}</a></nav></div>
  </div>'''


def alt_links(alts):
    return ''.join(f'<link rel="alternate" hreflang="{hl}" href="{e(url + p)}">' for hl, p in alts.items()) + \
        f'<link rel="alternate" hreflang="x-default" href="{e(url + alts["es-PR"])}">'


def write_page(lang, d, P, path, title, description, sections, graph, alts, *, preset_city=''):
    home = '/' if lang == 'es' else '/en/'
    other = alts['en-US'] if lang == 'es' else alts['es-PR']
    anchor = home if path != home else ''
    nav = ''.join(f'<a href="{anchor}#{s}">{e(label)}</a>' for s, label in zip(SECTIONS, d['nav']))
    subs = {
        'ciudades': [(f'{anchor}#ciudades', P['menuAllCities'])] + [
            (f"{home}{P['cities'][c['id']]['slug']}/", P['seeCity'].replace('{city}', c['name'])) for c in d['cities']],
        'preguntas': [(f'{anchor}#preguntas', P['menuFaq']), (f"{home}{P['pricePage']['slug']}/", P['menuPriceGuide'])],
    }
    header_nav = ''
    for s_id, label in zip(SECTIONS, d['nav']):
        if s_id not in subs:
            header_nav += f'<a href="{anchor}#{s_id}">{e(label)}</a>'
            continue
        current = ' aria-current="page"'
        links = ''.join(f'<a href="{href}"{current if href == path else ""}>{e(text)}</a>' for href, text in subs[s_id])
        header_nav += (f'<div class="nav__item" data-sub>'
                       f'<a href="{anchor}#{s_id}">{e(label)}</a>'
                       f'<button type="button" class="nav__toggle" aria-expanded="false" aria-controls="sub-{s_id}" '
                       f'aria-label="{e(P["menuMore"])} {e(label)}"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
                       f'<div class="nav__sub" id="sub-{s_id}">{links}</div></div>')
    seo = (f'<link rel="canonical" href="{e(url + path)}">' + alt_links(alts) +
           f'<meta property="og:url" content="{e(url + path)}"><meta property="og:locale" content="{OG_LOCALE[lang]}">'
           f'<meta property="og:locale:alternate" content="{OG_LOCALE["en" if lang == "es" else "es"]}">'
           f'<meta property="og:image" content="{e(url)}/assets/og-image.jpg"><meta property="og:image:width" content="1200">'
           f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="Sonrisas Colombia">'
           f'<meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(description)}">'
           f'<meta name="twitter:image" content="{e(url)}/assets/og-image.jpg">' + ld(graph))
    client = {k: fill(d[k]) for k in ('contactMessage', 'contactCity', 'contactTreatment', 'photosMessage')}
    gtm_head = ''
    gtm_body = ''
    if gtm_id:
        gtm_head = (f'''<!-- Google Tag Manager -->
<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
}})(window,document,'script','dataLayer','{gtm_id}');</script>
<!-- End Google Tag Manager -->''')
        gtm_body = (f'''<!-- Google Tag Manager (noscript) -->
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={gtm_id}"
height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<!-- End Google Tag Manager (noscript) -->''')
    meta_head = ''
    meta_body = ''
    if meta_pixel_id:
        meta_head = (f'''<!-- Meta Pixel Code -->
<script>!function(f,b,e,v,n,t,s){{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?
n.callMethod.apply(n,arguments):n.queue.push(arguments)}};if(!f._fbq)f._fbq=n;
n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}}(window,
document,'script','https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '{meta_pixel_id}');
fbq('track', 'PageView');</script>
<!-- End Meta Pixel Code -->''')
        meta_body = (f'''<!-- Meta Pixel (noscript) -->
<noscript><img height="1" width="1" style="display:none" alt=""
src="https://www.facebook.com/tr?id={meta_pixel_id}&amp;ev=PageView&amp;noscript=1"></noscript>
<!-- End Meta Pixel (noscript) -->''')
    values = dict(
        locale=e(d['locale']), title=e(title), description=e(description),
        gtmHead=gtm_head, gtmBody=gtm_body, metaHead=meta_head, metaBody=meta_body,
        robots='index,follow,max-image-preview:large' if indexable else 'noindex,nofollow', seo=seo, home=home,
        skip=e(d['skip']), menu=e(d['menu']), close=e(d['close']), nav=nav, navHeader=header_nav,
        otherUrl=other, otherLocale=d['otherLocale'], otherLabel=e(d['otherLabel']),
        headerCta=wa_button(d['headerCta'], 'btn btn--gold btn--sm hdr__cta'),
        sections=sections, footerLine=e(d['footerLine']), footerExtra=footer_extra(d, P, lang),
        privacy=e(d['privacy']), copyright=e(d['copyright']), year=str(date.today().year),
        privacyTitle=e(d['privacyTitle']), privacyText=e(d['privacyText']),
        privacyMore='' if not d.get('privacyMore') else f'<p>{e(d["privacyMore"])}</p>',
        floating=wa_button(d['ctaShort'], 'fab', f'aria-label="{e(d["headerCta"])}"'),
        mobileBar=wa_button(d['headerCta'], 'btn btn--gold btn--block'),
        client=json.dumps(client, ensure_ascii=False).replace('<', '\\u003c'),
        bodyAttrs=f' data-preset-city="{e(preset_city)}"' if preset_city else '',
    )
    html = bust_cache(TEMPLATE.substitute(values))
    target = SITE / path.lstrip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding='utf-8')
    return html


_HASHES = {}


def asset_version(rel):
    """Huella corta del contenido de un archivo de /assets/ (cambia solo si el archivo cambia)."""
    if rel not in _HASHES:
        f = SITE / rel.lstrip('/')
        if f.is_file():
            raw = f.read_bytes()
            # Git puede materializar archivos de texto con CRLF en Windows y LF
            # en Linux. La huella representa el contenido, no ese detalle local.
            if f.suffix.lower() in {'.css', '.js', '.svg'}:
                raw = raw.replace(b'\r\n', b'\n')
            _HASHES[rel] = hashlib.md5(raw).hexdigest()[:10]
        else:
            _HASHES[rel] = ''
    return _HASHES[rel]


def bust_cache(html):
    """Agrega ?v=<huella> a cada /assets/... para que los navegadores (incluido Safari en iPhone)
    descarguen la versión nueva apenas cambia un archivo, sin borrar caché a mano."""
    def repl(m):
        rel = m.group(1)
        v = asset_version(rel)
        return f'{rel}?v={v}' if v else rel
    return re.sub(r'(/assets/[A-Za-z0-9_./-]+\.(?:css|js|webp|avif|jpg|png|svg|woff2))(?![?\w])', repl, html)


config = {'whatsapp': whatsapp, 'siteUrl': url, 'ga4': os.getenv('PUBLIC_GA4_ID', ''),
          'metaPixel': meta_pixel_id, 'gtm': gtm_id,
          'trackingEnabled': bool(gtm_id or meta_pixel_id)}
(SITE / 'assets/config.js').write_text(
    'window.SONRISAS = ' + json.dumps(config) + ';\n', encoding='utf-8')

SITEMAP = []  # (path, alts)

for lang, d in CONTENT.items():
    P = PAGES[lang]
    home = '/' if lang == 'es' else '/en/'
    O = PAGES['en' if lang == 'es' else 'es']

    # ---- portada
    alts = {'es-PR': '/', 'en-US': '/en/'}
    sections = ''.join([
        render_hero(d, lang), render_xmas_home(d, P, home), render_results(d), render_treatments(d), render_calculator(d),
        render_includes(d), render_steps(d), render_cities(d, P, home), render_team(d),
        render_faq(d), render_closing(d),
    ])
    graph = page_graph(d, lang, home, d['title'], d['description'], faqs=d['faqs'], extra=[howto_schema(d)])
    html = write_page(lang, d, P, home, fill(d['title']), fill(d['description']), sections, graph, alts)
    SITEMAP.append((home, alts))
    if lang == 'es':
        (SITE / 'es').mkdir(exist_ok=True)
        (SITE / 'es' / 'index.html').write_text(html, encoding='utf-8')

    # ---- páginas por ciudad
    for c in d['cities']:
        cp = P['cities'][c['id']]
        path = f"{home}{cp['slug']}/"
        alts = {'es-PR': f"/{PAGES['es']['cities'][c['id']]['slug']}/", 'en-US': f"/en/{PAGES['en']['cities'][c['id']]['slug']}/"}
        crumbs = [(P['home'], home), (c['name'], path)]
        sections = ''.join([
            page_hero(d, P, crumbs, cp['h1'], fill(cp['lead']), city_media(d, c['id'])),
            render_why(P['whyTitle'].replace('{city}', c['name']), cp['why']),
            render_places(P, c['id'], c['name']),
            render_xmas_city(d, P, home, c['id'], c['name']),
            render_treatments(d), render_steps(d, c['name']), render_travel(d, P, lang, c['id']),
            render_faq(d, P['cityFaqTitle'].replace('{city}', c['name']), cp['faqs']), render_closing(d),
        ])
        graph = page_graph(d, lang, path, cp['title'], cp['description'], faqs=cp['faqs'], crumbs=crumbs)
        write_page(lang, d, P, path, fill(cp['title']), fill(cp['description']), sections, graph, alts, preset_city=c['name'])
        SITEMAP.append((path, alts))

    # ---- guía de precios
    pp = P['pricePage']
    path = f"{home}{pp['slug']}/"
    alts = {'es-PR': f"/{PAGES['es']['pricePage']['slug']}/", 'en-US': f"/en/{PAGES['en']['pricePage']['slug']}/"}
    crumbs = [(P['home'], home), (fill(pp['h1']).replace('\n', ' '), path)]
    updated = f'<p class="updated">{e(P["updatedLabel"])} <time datetime="{PRICES_UPDATED}">{e(P["updatedText"])}</time></p>'
    sections = ''.join([
        page_hero(d, P, crumbs, pp['h1'], fill(pp['lead']), media=render_comparison('hero', lang, d['comparisonTitle'], hero=True), extra=updated),
        render_price_table(d, P), render_calculator(d),
        render_faq(d, d['faqTitle'], pp['faqs'] + d['faqs'][1:3]), render_closing(d),
    ])
    graph = page_graph(d, lang, path, pp['title'], pp['description'], faqs=pp['faqs'] + d['faqs'][1:3], crumbs=crumbs)
    write_page(lang, d, P, path, fill(pp['title']), fill(pp['description']), sections, graph, alts)
    SITEMAP.append((path, alts))

# ---------------------------------------------------------------- archivos de apoyo


AI_BOTS = ['GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'Perplexity-User', 'ClaudeBot', 'Claude-SearchBot',
           'Claude-User', 'Google-Extended', 'Applebot-Extended', 'Bingbot']
if indexable:
    robots = 'User-agent: *\nAllow: /\n\n' + ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in AI_BOTS) + f'Sitemap: {url}/sitemap.xml\n'
else:
    robots = 'User-agent: *\nDisallow: /\n'
(SITE / 'robots.txt').write_text(robots, encoding='utf-8')

sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for path, alts in SITEMAP:
    links = ''.join(f'<xhtml:link rel="alternate" hreflang="{hl}" href="{e(url + p)}"/>' for hl, p in alts.items())
    sm.append(f'<url><loc>{e(url + path)}</loc><lastmod>{PRICES_UPDATED}</lastmod>{links}</url>')
sm.append('</urlset>')
(SITE / 'sitemap.xml').write_text('\n'.join(sm), encoding='utf-8')

es, en, Pes, Pen = CONTENT['es'], CONTENT['en'], PAGES['es'], PAGES['en']
city_list_es = [c['name'] for c in es['cities']]
city_list_en = [c['name'] for c in en['cities']]
city_names_es = ', '.join(city_list_es[:-1]) + ' y ' + city_list_es[-1]
city_names_en = ', '.join(city_list_en[:-1]) + ', and ' + city_list_en[-1]
llms = f"""# Sonrisas Colombia

> Diseño de sonrisa (carillas en resina y porcelana, y ortodoncia) en {city_names_es}, Colombia, para pacientes que viajan desde Puerto Rico y Estados Unidos. Valoración virtual gratis por WhatsApp. / Smile design (composite and porcelain veneers, orthodontics) in {city_names_en}, Colombia, for patients traveling from Puerto Rico and the U.S. Free virtual consultation on WhatsApp.

## Datos clave / Key facts

- Carillas en resina / Composite veneers: desde / from USD {TOKENS['resin']} por diente / per tooth (Puerto Rico ≈ USD {TOKENS['prResin']}, EE. UU./U.S. ≈ USD {TOKENS['usResin']}).
- Carillas en porcelana / Porcelain veneers: desde / from USD {TOKENS['porcelain']} por diente / per tooth (Puerto Rico ≈ USD {TOKENS['prPorcelain']}, EE. UU./U.S. ≈ USD {TOKENS['usPorcelain']}).
- Precios de referencia actualizados / Reference prices updated: {PRICES_UPDATED}. El precio final se confirma en la valoración / Final price confirmed at consultation.
- Días en Colombia (referencia) / Days in Colombia (reference): resina 3–5, porcelana 7–10.
- Ciudades / Cities: {', '.join(c['name'] for c in CONTENT['es']['cities'])}.
- Equipo / Team: {', '.join(f"Dra. {doc['name']} ({doc['role']})" for doc in es['doctors'])}.
- Contacto / Contact: WhatsApp +{whatsapp} — https://wa.me/{whatsapp}
- Vuelos y hospedaje no incluidos / Flights and lodging not included.

## Páginas / Pages

- [Inicio (español)]({url}/): tratamientos, calculadora de ahorro, ciudades, odontólogas y preguntas frecuentes.
- [Home (English)]({url}/en/)
- [{fill(Pes['pricePage']['h1']).replace(chr(10), ' ')}]({url}/{Pes['pricePage']['slug']}/)
- [{fill(Pen['pricePage']['h1']).replace(chr(10), ' ')}]({url}/en/{Pen['pricePage']['slug']}/)
""" + ''.join(f"- [Carillas en {c['name']}]({url}/{Pes['cities'][c['id']]['slug']}/) · [Veneers in {c['name']}]({url}/en/{Pen['cities'][c['id']]['slug']}/)\n" for c in es['cities']) + """
## Preguntas frecuentes / FAQ

""" + ''.join(f"### {fill(q)}\n{fill(a)}\n\n" for q, a in es['faqs'])
(SITE / 'llms.txt').write_text(llms, encoding='utf-8')

print(f'Built {len(SITEMAP)} pages (ES/EN) for {url}. Indexing: {indexable}. WhatsApp: +{whatsapp}')
