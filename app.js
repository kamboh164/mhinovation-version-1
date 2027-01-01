(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  $('#year').textContent = new Date().getFullYear();

  // Menu
  const menu = $('.menu-toggle'), nav = $('#navlinks');
  const setMenu = open => { nav.classList.toggle('open', open); menu.setAttribute('aria-expanded', open); menu.setAttribute('aria-label', open ? 'Close menu' : 'Open menu'); };
  menu.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
  nav.addEventListener('click', e => e.target.closest('a') && setMenu(false));
  addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) { setMenu(false); menu.focus(); } });
  document.addEventListener('click', e => !e.target.closest('.header') && setMenu(false));

  // FAQ
  $$('.faq-q').forEach(button => button.addEventListener('click', () => {
    const open = button.getAttribute('aria-expanded') !== 'true';
    button.setAttribute('aria-expanded', open); button.nextElementSibling.classList.toggle('open', open);
  }));

  let toastTimer;
  function toast(message) { const el = $('.toast'); el.textContent = message; el.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 4000); }

  // Showcase filters
  const pressOnly = (buttons, active) => buttons.forEach(b => { b.classList.toggle('active', b === active); b.setAttribute('aria-pressed', b === active); });
  const filters = $$('.filter');
  filters.forEach(button => button.addEventListener('click', () => {
    pressOnly(filters, button); const f = button.dataset.filter;
    $$('.showcase-card').forEach(card => card.hidden = f !== 'all' && card.dataset.category !== f);
  }));

  // Choices travel between pages in the address, e.g. studio.html?style=rigid&color=%23171717
  const root = document.documentElement.dataset.root || '', params = new URLSearchParams(location.search);

  // Box studio controls (the 3D part lives in studio.js and loads when scrolled near)
  const preview = $('.preview');
  if (preview) {
  const names = { mailer: 'Mailer Box', rigid: 'Rigid Box', retail: 'Tuck Top', sleeve: 'Sleeve' };
  const finishes = { matte: 'Matte Lamination', natural: 'Soft Touch', gloss: 'Spot UV Gloss', foil: 'Foil Stamping' };
  const state = { style: 'mailer', color: '#00a3da', finish: 'matte', print: 'full', text: 'Your brand', open: true };
  state.style = preview.dataset.style || state.style;
  let studio = null;
  const styles = $$('.choice[data-style]'), swatches = $$('.swatch'), toggle = $('#toggleOpen');
  function update(change) {
    Object.assign(state, change);
    pressOnly(styles, styles.find(b => b.dataset.style === state.style));
    pressOnly(swatches, swatches.find(b => b.dataset.color === state.color));
    const colour = swatches.find(b => b.dataset.color === state.color).getAttribute('aria-label'), name = state.text.trim();
    const quote = $('#quoteThis'), open = $('#openStudio');
    if (quote && !$('#quoteForm')) quote.href = root + 'contact.html?' + new URLSearchParams({ style: names[state.style], details: `${names[state.style]} in ${colour}, ${finishes[state.finish]}, ${$('#printStyle').selectedOptions[0].text.toLowerCase()}.` + (name ? ` Name on box: ${name}.` : '') });
    if (open) open.href = root + 'studio.html?' + new URLSearchParams({ style: state.style, color: state.color, name });
    $('#finishSummary').textContent = `${names[state.style]}, ${finishes[state.finish]}`;
    toggle.textContent = state.open ? 'Close box' : 'Open box'; toggle.setAttribute('aria-pressed', state.open);
    studio?.update(state);
  }
  styles.forEach(b => b.addEventListener('click', () => update({ style: b.dataset.style })));
  swatches.forEach(b => b.addEventListener('click', () => update({ color: b.dataset.color })));
  $('#finish')?.addEventListener('change', e => update({ finish: e.target.value }));
  $('#printStyle')?.addEventListener('change', e => update({ print: e.target.value }));
  $('#brandText').addEventListener('input', e => update({ text: e.target.value }));
  toggle.addEventListener('click', () => update({ open: !state.open }));
  // When the quote form is on the same page (home), fill it in directly
  $('#quoteForm') && $('#quoteThis')?.addEventListener('click', () => {
    const fields = $('#quoteForm').elements, colour = swatches.find(b => b.dataset.color === state.color).getAttribute('aria-label');
    fields.style.value = names[state.style];
    fields.details.value = `${names[state.style]} in ${colour}, ${finishes[state.finish]}, ${$('#printStyle').selectedOptions[0].text.toLowerCase()}.` + (state.text.trim() ? ` Name on box: ${state.text.trim()}.` : '');
  });
  const from = {};
  if (names[params.get('style')]) from.style = params.get('style');
  if (swatches.some(b => b.dataset.color === params.get('color'))) from.color = params.get('color');
  if (finishes[params.get('finish')] && $('#finish')) { from.finish = params.get('finish'); $('#finish').value = from.finish; }
  if (params.has('name')) { from.text = params.get('name').slice(0, 14); $('#brandText').value = from.text; }
  update(from);

  const status = $('.preview-status');
  const load = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('Could not load ' + src)); document.head.append(s); });
  async function startStudio() {
    try {
      await Promise.all([load('https://cdnjs.cloudflare.com/ajax/libs/three.js/0.159.0/three.min.js'), load(root + 'models/studio-models.js'), load(root + 'studio.js')]);
      await Promise.race([document.fonts?.load('700 40px Poppins'), new Promise(r => setTimeout(r, 1500))]).catch(() => {});
      studio = window.MHStudio($('#boxCanvas'), state); status.textContent = '';
    } catch (error) {
      console.warn('3D preview unavailable:', error);
      $('#boxCanvas').hidden = true; toggle.hidden = true; const still = $('.preview-fallback'); still.src = root + 'assets/renders/mailer-1200.webp'; still.hidden = false; status.textContent = '';
    }
  }
  const near = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) { near.disconnect(); startStudio(); } }, { rootMargin: '900px' });
  near.observe(preview);
  }

  // Forms open the visitor's email app
  const mail = (subject, body) => { location.href = `mailto:sales@mhinovation.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`; };
  const form = $('#quoteForm');
  if (form) {
    const wanted = (params.get('style') || '').toLowerCase(), select = form.elements.style;
    const match = [[/mailer/, 'Mailer Box'], [/rigid|retail box/, 'Rigid Box'], [/display/, 'Retail display'], [/carrier|insert/, 'Carrier or insert'], [/sleeve/, 'Sleeve'], [/tuck|cosmetic|carton|food/, 'Tuck Top']].find(([re]) => re.test(wanted));
    if (match) select.value = match[1];
    if (params.get('details')) form.elements.details.value = params.get('details').slice(0, 600);
    else if (params.get('like')) form.elements.details.value = `Something similar to ${params.get('like').slice(0, 80)}.`;
  }
  form?.addEventListener('submit', event => {
    event.preventDefault(); const d = new FormData(event.currentTarget), v = k => d.get(k) || 'Not provided';
    mail(`Custom packaging project - ${d.get('company') || d.get('name')}`, `Name: ${v('name')}\nEmail: ${v('email')}\nPhone: ${v('phone')}\nCompany: ${v('company')}\nBox style: ${v('style')}\nQuantity: ${v('quantity')}\nProject details: ${v('details')}`);
    toast('Your email app is opening with the project details.');
  });
  $('#newsletterForm').addEventListener('submit', event => {
    event.preventDefault(); mail('Packaging tips subscription', `Please add ${$('#newsletterEmail').value} to packaging updates.`);
    toast('Your email app is opening to request the subscription.');
  });
})();
