// Maine First legislative war room roster: data/roster.json (scrape_legislature.py)
(async () => {
  const grid = document.getElementById('roster-grid');
  if (!grid) return;
  const d = await (await fetch('data/roster.json')).json();
  const all = [...d.senate, ...d.house];
  const q = document.getElementById('roster-q'), ch = document.getElementById('roster-chamber');
  const count = document.getElementById('roster-count');
  function card(m) {
    const cls = m.party === 'R' ? 'rep' : m.party === 'D' ? 'dem' : 'mid';
    const img = m.photo ? `<img loading="lazy" src="${m.photo}" alt="${m.name}">` : '<div class="no-photo">No photo</div>';
    const where = m.town || m.county || '';
    const map = m.map_url ? `<a href="${m.map_url}">District map</a>` : m.maps_index_url ? `<a href="${m.maps_index_url}">District maps</a>` : '';
    const page = m.page || null;
    const pic = page ? `<a href="${page}" aria-label="${m.name} — Maine First profile">${img}</a>` : img;
    const name = page ? `<a href="${page}">${m.name}</a>` : m.name;
    const mine = page ? `<a href="${page}">Maine First profile</a> · ` : '';
    return `<article class="member ${cls}">${pic}<h3>${name}</h3>
      <p>${m.chamber === 'senate' ? 'Senate' : 'House'}${m.district ? ' District ' + m.district : ' · Tribal'} · ${m.party || '—'}${where ? ' · ' + where : ''}</p>
      <p>${mine}<a href="${m.profile_url}">Official profile</a>${map ? ' · ' + map : ''}</p></article>`;
  }
  function render() {
    const term = (q.value || '').toLowerCase();
    const rows = all.filter(m => (!ch.value || m.chamber === ch.value) &&
      (!term || `${m.name} ${m.town || ''} ${m.county || ''} ${m.district || ''}`.toLowerCase().includes(term)));
    grid.innerHTML = rows.map(card).join('');
    count.textContent = `${rows.length} shown · ${d.counts.house} House · ${d.counts.senate} Senate · scraped ${d.scraped_at.slice(0,10)}`;
  }
  q.addEventListener('input', render); ch.addEventListener('change', render); render();
})();
