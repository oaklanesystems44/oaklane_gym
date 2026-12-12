// Cloudflare Pages Function: POST /api/lead
// Przyjmuje formularz franczyzy i przekazuje go do Google Apps Script (arkusz Google).
// Adres wdrożonego skryptu ustawia się w Cloudflare: Pages > oaklane-gym > Settings >
// Variables and Secrets jako zmienną GAS_URL (https://script.google.com/macros/s/.../exec).

const FIELDS = [
  'name', 'email', 'phone', 'city', 'premises', 'clubs', 'start', 'experience', 'message',
  'consent_contact', 'consent_marketing', 'lang', 'page',
  'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'gclid', 'fbclid', 'referrer',
];

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });

export async function onRequestPost({ request, env }) {
  let form;
  try {
    form = await request.formData();
  } catch {
    return json({ ok: false, error: 'bad_request' }, 400);
  }

  // Pułapka na boty (ukryte pole "company"): udajemy sukces, nic nie zapisujemy.
  if ((form.get('company') || '').toString().trim() !== '') return json({ ok: true });

  const data = {};
  for (const k of FIELDS) data[k] = (form.get(k) || '').toString().trim().slice(0, 2000);

  if (data.name.length < 3 || !/^\S+@\S+\.\S+$/.test(data.email) || data.phone.length < 7 || data.consent_contact !== 'yes') {
    return json({ ok: false, error: 'invalid' }, 422);
  }

  data.country = request.cf?.country || '';
  data.user_agent = (request.headers.get('User-Agent') || '').slice(0, 300);

  if (!env.GAS_URL) return json({ ok: false, error: 'not_configured' }, 503);

  const body = new URLSearchParams(data);
  if (env.GAS_SECRET) body.set('secret', env.GAS_SECRET);

  try {
    const r = await fetch(env.GAS_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: body.toString(),
      redirect: 'follow',
    });
    const text = await r.text();
    if (!r.ok || !text.includes('"ok":true')) return json({ ok: false, error: 'upstream' }, 502);
    return json({ ok: true });
  } catch {
    return json({ ok: false, error: 'upstream' }, 502);
  }
}
