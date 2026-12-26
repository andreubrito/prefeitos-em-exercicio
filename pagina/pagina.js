/* Página da base de prefeitos em exercício. Lê pagina/dados.json (ou os dados embutidos, na versão de um arquivo só). */
{
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const limpo = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
  const br = d => (d || '').split('-').reverse().join('/');
  const mil = n => Number(n || 0).toLocaleString('pt-BR');
  const link = (u, t) => /^https?:\/\//.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t);
  const PARTIDOS = { REPUBLICANOS: 'Republicanos', SOLIDARIEDADE: 'Solidariedade', PODE: 'Podemos', AVANTE: 'Avante', 'UNIÃO': 'União Brasil', CIDADANIA: 'Cidadania', REDE: 'Rede', NOVO: 'Novo', MOBILIZA: 'Mobiliza', AGIR: 'Agir', DEMOCRATA: 'Democrata' };
  const partido = s => PARTIDOS[s] || s || '';
  const CONFLITO = 'com aviso de dúvida', DUVIDA = 'a confirmar', ELEITO = 'eleito em 2024', POR = innerWidth <= 760 ? 20 : 50;
  const GRAUS = { A: 'ato assinado, ou notícia ou ato lido, com data', B: 'dois cadastros públicos ou mais com o mesmo nome', C: 'um cadastro público só' };
  const PROVAS = { 'notícia ou ato': 'filiação publicada', 'registro do TSE': 'registro do TSE', 'eleição': 'sigla da eleição, pode ter mudado' };
  let D, L = [], porIbge = {}, pag = 0, ordem = ['populacao', -1], escolhida = '';

  const nome = x => x.urna || x.prefeito;
  const juntas = $('fotos') && JSON.parse($('fotos').textContent);      // na versão de um arquivo só, as fotos vêm embutidas
  let retratar = null;
  window.paginaFoto = f => { retratar = f; };      // quem hospeda a página com as fotos juntas em folhas desenha de outro jeito
  const foto = (x, classe, preguica) => x.foto && retratar ? retratar(x, classe, classe === 'retrato' ? 'Foto de ' + esc(nome(x)) : '') : x.foto ? `<img class="${classe}" src="${juntas ? 'data:image/avif;base64,' + juntas[x.ibge] : `fotos/${x.ibge}.jpg`}" width="161" height="225" alt="${classe === 'retrato' ? 'Foto de ' + esc(nome(x)) : ''}"${preguica ? ' loading="lazy" decoding="async"' : ''}>` : '';
  const situacao = x => x.situacao + (x.situacao === ELEITO ? ', no cargo desde 01/01/2025' : x.desde ? `, desde ${br(x.desde)}` : '');

  const maiuscula = t => t[0].toUpperCase() + t.slice(1);
  const diaDaSaida = s => s.em ? `em ${br(s.em)}` : s.ate ? `até ${br(s.ate)}` : '';

  function ficha(x) {
    const eleito = x.eleito ? `${esc(x.eleito)}<small>${x.eleito_partido ? esc(partido(x.eleito_partido)) + ', ' : ''}eleição de ${br(x.eleito_em)}</small>` : 'Sem eleito na base do TSE';
    const linhas = [];
    if (x.situacao !== DUVIDA) {
      const p = x.partido ? esc(partido(x.partido)) : 'Sem sigla atual conhecida';
      const de = x.prova === 'registro do TSE' ? x.partido_fonte : PROVAS[x.prova] || x.prova || x.partido_fonte;
      linhas.push(['Partido', `${p}<small>${x.partido_url ? link(x.partido_url, x.partido_fonte || de) : esc(de)}${x.partido_data && !de.includes(br(x.partido_data)) ? ', ' + br(x.partido_data) : ''}</small>${x.duvida ? `<small class="outra">${esc(x.duvida)}</small>` : ''}`]);
      linhas.push(['Grau de prova', `${esc(x.grau)}<small>${esc(GRAUS[x.grau])}</small>`]);
      linhas.push([x.fontes.length > 1 ? 'Fontes do nome' : 'Fonte do nome', `<ul>${x.fontes.map(f => `<li>${link(f[2], f[0])}${f[1] ? `<small>${br(f[1])}</small>` : ''}</li>`).join('')}</ul>`]);
    }
    if (x.situacao !== ELEITO) linhas.push(['Venceu a eleição', eleito]);
    if (x.saidas.length) linhas.push([x.saidas.length > 1 ? 'Quem saiu, e por quê' : 'Por que mudou', `<ul>${x.saidas.map(s => `<li>${esc(s.nome)}${s.partido ? ` (${esc(partido(s.partido))})` : ''}: ${esc([s.motivo, diaDaSaida(s)].filter(Boolean).join(', '))}<small>${[s.posse ? '' : 'Não chegou a tomar posse.', s.detalhe, s.volta ? 'Pode voltar ao cargo.' : ''].filter(Boolean).map(esc).join(' ')} ${link(s.url, s.fonte)}${s.data ? ', ' + br(s.data) : ''}</small></li>`).join('')}</ul>`]);
    if (x.sq) linhas.push(['Última candidatura', `${esc(x.cand_cargo[0].toUpperCase() + x.cand_cargo.slice(1))}, eleição de ${br(x.cand_data)}<small>SQ_CANDIDATO ${esc(x.sq)}, arquivo de ${x.cand_ano} do TSE</small>`]);
    $('ficha').innerHTML = `<p class="onde"><span>${esc(x.municipio)}, ${esc(D.ufs[x.uf] === x.municipio ? x.uf : D.ufs[x.uf])}</span><span>${mil(x.populacao)} habitantes</span></p>` +
      (x.situacao === DUVIDA ? `<h2>A confirmar</h2><p class="civil">Não há prova suficiente de quem está no cargo.</p><p class="duvida">${esc(x.motivo)}</p>`
        : `<div class="quem">${foto(x, 'retrato')}<div><h2>${esc(nome(x))}</h2>${x.urna && limpo(x.urna) !== limpo(x.prefeito) ? `<p class="civil">${esc(x.prefeito)}</p>` : ''}<p class="sit">${esc(situacao(x)[0].toUpperCase() + situacao(x).slice(1))}</p></div></div>`) +
      `<dl>${linhas.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl>`;
  }

  // ---------- busca ----------
  let achados = [], foco = -1;
  function procurar() {
    const q = limpo($('cidade').value), ul = $('achados');
    if (q.length < 2) return fechar();
    const ps = q.split(' ');
    const nota = x => (x.kc === q ? 0 : x.kc.startsWith(q) ? 1 : x.kc.includes(' ' + q) ? 2 : ps.every(p => (x.kc + ' ' + x.uf.toLowerCase()).includes(p)) ? 3 : ps.every(p => x.kn.includes(p)) ? 4 : 9);
    achados = L.map(x => [nota(x), x]).filter(a => a[0] < 9).sort((a, b) => a[0] - b[0] || b[1].populacao - a[1].populacao).slice(0, 8).map(a => a[1]);
    foco = achados.length ? 0 : -1;
    ul.innerHTML = achados.length ? achados.map((x, i) => `<li role="option" id="op-${i}" data-i="${i}" aria-selected="${i === foco}">${esc(x.municipio)}, ${x.uf}<span>${x.situacao === DUVIDA ? 'a confirmar' : esc(nome(x))}</span></li>`).join('') : '<li class="nada">Nenhuma cidade ou prefeito com esse nome.</li>';
    ul.hidden = false;
    $('cidade').setAttribute('aria-expanded', 'true');
    marcar();
  }
  function marcar() {
    [...$('achados').children].forEach((li, i) => { if (li.dataset.i) li.setAttribute('aria-selected', i === foco); });
    foco >= 0 ? $('cidade').setAttribute('aria-activedescendant', 'op-' + foco) : $('cidade').removeAttribute('aria-activedescendant');
  }
  function fechar() { $('achados').hidden = true; $('cidade').setAttribute('aria-expanded', 'false'); $('cidade').removeAttribute('aria-activedescendant'); foco = -1; achados = []; }
  function escolher(x, rolar) {
    escolhida = x.ibge;
    ficha(x);
    endereco();
    if (rolar || innerWidth <= 960) $('ficha').scrollIntoView({ block: rolar ? 'center' : 'start' });
  }

  // ---------- lista ----------
  const valor = id => $(id).value;
  function filtradas() {
    const [uf, sit, part, prova, grau, saida] = ['f-uf', 'f-sit', 'f-part', 'f-prova', 'f-grau', 'f-saida'].map(valor);
    const r = L.filter(x => (!uf || x.uf === uf) && (!sit || (sit === 'mudou' ? x.situacao !== ELEITO && x.situacao !== DUVIDA : x.situacao === sit)) && (!part || x.partido === part) && (!prova || (prova === CONFLITO ? x.duvida : x.prova === prova)) && (!grau || x.grau === grau) && (!saida || x.porque === saida));
    const [c, s] = ordem, k = x => c === 'populacao' ? x.populacao : c === 'municipio' ? x.kc : c === 'prefeito' ? limpo(nome(x)) : c === 'partido' ? partido(x.partido) : x[c] || '';
    return r.map(x => [k(x), x]).sort((a, b) => (c !== 'populacao' && (a[0] === '') - (b[0] === '')) || (a[0] > b[0] ? s : a[0] < b[0] ? -s : 0) || b[1].populacao - a[1].populacao).map(a => a[1]);
  }
  function lista() {
    const r = filtradas(), n = Math.max(1, Math.ceil(r.length / POR));
    pag = Math.min(Math.max(pag, 0), n - 1);
    $('conta').textContent = r.length === 1 ? '1 cidade' : `${mil(r.length)} cidades`;
    $('csv').disabled = !r.length;
    $('tabela').tBodies[0].innerHTML = r.slice(pag * POR, pag * POR + POR).map(x => `<tr><td><a href="?cidade=${x.ibge}" data-c="${x.ibge}">${esc(x.municipio)}, ${x.uf}</a></td><td>${x.situacao === DUVIDA ? '<span class="aconf">A confirmar</span>' : `<span class="pes">${foto(x, 'mini', true)}<span>${esc(nome(x))}</span></span>`}</td><td>${x.situacao === DUVIDA ? `<small class="so">${esc(x.motivo)}</small>` : esc(x.situacao) + (x.desde || x.porque ? `<small>${[x.desde ? `desde ${br(x.desde)}` : '', x.porque ? `saída de quem venceu: ${esc(x.porque)}` : ''].filter(Boolean).join('; ')}</small>` : '')}</td><td>${x.situacao === DUVIDA ? '' : `${esc(partido(x.partido)) || 'sem sigla'}<small>${esc(x.prova || x.partido_fonte)}${x.duvida ? ', com aviso de dúvida' : ''}</small>`}</td><td>${x.grau ? 'grau ' + x.grau : ''}</td><td>${br(x.conferido)}</td></tr>`).join('') || '<tr><td colspan="6">Nenhuma cidade com esses filtros.</td></tr>';
    $('pagina').textContent = `${pag + 1} de ${mil(n)}`;
    $('antes').disabled = pag === 0;
    $('depois').disabled = pag >= n - 1;
    document.querySelectorAll('#tabela thead button').forEach(b => { const th = b.parentNode; b.dataset.o === ordem[0] ? th.setAttribute('aria-sort', ordem[1] > 0 ? 'ascending' : 'descending') : th.removeAttribute('aria-sort'); });
  }
  function baixar() {
    const cols = ['ibge', 'municipio', 'uf', 'populacao', 'prefeito', 'nome_de_urna', 'situacao', 'desde', 'grau_de_prova', 'conferido_em', 'fontes', 'enderecos', 'motivo_da_duvida', 'partido', 'partido_prova', 'partido_fonte', 'partido_data', 'partido_endereco', 'partido_duvida', 'eleito', 'partido_do_eleito', 'eleito_em', 'sq_candidato', 'candidatura_ano', 'candidatura_cargo', 'candidatura_data', 'saiu', 'motivo_da_saida', 'saiu_em', 'saiu_ate'];
    const linha = x => [x.ibge, x.municipio, x.uf, x.populacao, x.prefeito, x.urna, x.situacao, x.desde, x.grau, x.conferido, x.fontes.map(f => f[0] + (f[1] ? ` (${f[1]})` : '')).join(' | '), x.fontes.map(f => f[2]).join(' | '), x.motivo, x.partido, x.prova, x.partido_fonte, x.partido_data, x.partido_url, x.duvida, x.eleito, x.eleito_partido, x.eleito_em, x.sq, x.cand_ano || '', x.cand_cargo, x.cand_data, ...(x.saidas[0] ? [x.saidas[0].nome, x.saidas[0].motivo, x.saidas[0].em, x.saidas[0].ate] : ['', '', '', ''])];
    const campo = v => /[",\n]/.test(v = String(v ?? '')) ? `"${v.replace(/"/g, '""')}"` : v;
    guardar(new Blob(['\ufeff' + [cols, ...filtradas().map(linha)].map(l => l.map(campo).join(',')).join('\n') + '\n'], { type: 'text/csv' }), `prefeitos-${D.edicao}-selecao.csv`);
  }
  let salvar = null;
  function guardar(blob, arquivo) {
    if (salvar) return salvar(blob, arquivo);
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = arquivo;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  // quem hospeda a página num quadro fechado pode oferecer outro jeito de salvar arquivo
  window.paginaSalvar = f => { salvar = f; };

  // ---------- gráficos ----------
  const conta = (r, f) => r.reduce((m, x) => { const k = f(x); if (k) m[k] = (m[k] || 0) + 1; return m; }, {});
  function barras() {
    const todas = conta(L, x => x.uf), mudou = conta(L.filter(x => x.situacao !== ELEITO && x.situacao !== DUVIDA), x => x.uf);
    const uf = Object.keys(todas).map(k => [k, (mudou[k] || 0) / todas[k], mudou[k] || 0]).sort((a, b) => b[1] - a[1] || todas[b[0]] - todas[a[0]]), maior = uf[0][1];
    $('mudou').innerHTML = uf.map(([k, p, n]) => `<button type="button" class="barra" data-uf="${k}"><span>${esc(D.ufs[k])}</span><span class="fio"><b style="width:${(100 * p / maior).toFixed(1)}%"></b></span><span>${n} de ${mil(todas[k])}</span></button>`).join('');
    const mm = Math.max(1, ...D.motivos.map(a => a[1]));
    $('motivos').innerHTML = D.motivos.map(([k, n]) => `<button type="button" class="barra" data-saida="${esc(k)}"><span>${esc(maiuscula(k))}</span><span class="fio"><b style="width:${(100 * n / mm).toFixed(1)}%"></b></span><span>${mil(n)}</span></button>`).join('');
    const ult = L.flatMap(x => x.saidas.filter(s => s.em.length === 10).map(s => [s.em, x, s])).sort((a, b) => b[0] < a[0] ? -1 : 1).slice(0, 8);
    $('ultimas').innerHTML = ult.map(([d, x, s]) => `<li><span>${br(d)}</span><span><a href="?cidade=${x.ibge}" data-c="${x.ibge}">${esc(x.municipio)}, ${x.uf}</a><small>${esc(s.nome)}: ${esc(s.motivo)}. ${link(s.url, s.fonte)}</small></span></li>`).join('');
    const p = D.cobertura.partidos_por, tot = D.cobertura.municipios;
    const pv = [['Notícia ou ato de filiação', p.lido, ''], ['Registro do TSE', p.tse, ''], ['Só a eleição de 2024', p.eleicao, 'clara'], ['Sem sigla', p.nenhum, 'clara']], mp = Math.max(...pv.map(a => a[1] || 0));
    $('provas').innerHTML = pv.map(([t, n, c]) => `<div class="barra"><span>${t}</span><span class="fio"><b class="${c}" style="width:${(100 * (n || 0) / mp).toFixed(1)}%"></b></span><span>${mil(n)}</span></div>`).join('');
    const firme = conta(L.filter(x => x.prova && x.prova !== 'eleição'), x => x.partido), tudo = conta(L, x => x.partido);
    const pt = Object.entries(tudo).sort((a, b) => b[1] - a[1]), alto = pt[0][1];
    $('partidos').innerHTML = pt.slice(0, 16).map(([k, n]) => `<button type="button" class="barra" data-part="${esc(k)}"><span>${esc(partido(k))}</span><span class="fio"><b style="width:${(100 * (firme[k] || 0) / alto).toFixed(1)}%"></b><b class="clara" style="width:${(100 * (n - (firme[k] || 0)) / alto).toFixed(1)}%"></b></span><span>${mil(n)}</span></button>`).join('');
  }

  // ---------- endereço da página ----------
  const NA_URL = { uf: 'f-uf', sit: 'f-sit', partido: 'f-part', prova: 'f-prova', grau: 'f-grau', saida: 'f-saida' };
  function endereco() {
    const u = new URLSearchParams();
    if (escolhida) u.set('cidade', escolhida);
    for (const k in NA_URL) if (valor(NA_URL[k])) u.set(k, valor(NA_URL[k]));
    try { history.replaceState(null, '', (u.size ? '?' + u : location.pathname) + location.hash); } catch { /* quadro fechado: segue sem gravar o filtro no endereço */ }
  }
  function mudar() { pag = 0; lista(); endereco(); }

  function ligar() {
    const c = $('cidade');
    c.addEventListener('input', procurar);
    c.addEventListener('focus', procurar);
    c.addEventListener('blur', () => setTimeout(fechar, 150));
    c.addEventListener('keydown', e => {
      if (e.key === 'Escape') return fechar();
      if (!achados.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); foco = (foco + (e.key === 'ArrowDown' ? 1 : achados.length - 1)) % achados.length; marcar(); }
      if (e.key === 'Enter') { e.preventDefault(); const x = achados[foco]; c.value = `${x.municipio}, ${x.uf}`; fechar(); escolher(x); }
    });
    $('achados').addEventListener('mousedown', e => { const li = e.target.closest('li[data-i]'); e.preventDefault(); if (li) { const x = achados[li.dataset.i]; c.value = `${x.municipio}, ${x.uf}`; fechar(); escolher(x); } });
    $('filtros').addEventListener('change', mudar);
    $('filtros').addEventListener('submit', e => e.preventDefault());
    $('filtros').addEventListener('reset', () => setTimeout(() => { ordem = ['populacao', -1]; mudar(); }));
    $('tabela').addEventListener('click', e => {
      const b = e.target.closest('button[data-o]'), a = e.target.closest('a[data-c]');
      if (b) { ordem = [b.dataset.o, ordem[0] === b.dataset.o ? -ordem[1] : 1]; pag = 0; lista(); }
      if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); escolher(porIbge[a.dataset.c], true); }
    });
    const virar = n => { pag += n; lista(); $('cidades').scrollIntoView(); };
    $('antes').addEventListener('click', () => virar(-1));
    $('depois').addEventListener('click', () => virar(1));
    $('csv').addEventListener('click', baixar);
    const so = (id, v, mais) => { $('filtros').reset(); setTimeout(() => { $(id).value = v; if (mais) $(mais[0]).value = mais[1]; mudar(); $('cidades').scrollIntoView(); }, 5); };
    $('motivos').addEventListener('click', e => { const b = e.target.closest('[data-saida]'); if (b) so('f-saida', b.dataset.saida); });
    $('ultimas').addEventListener('click', e => { const a = e.target.closest('a[data-c]'); if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); escolher(porIbge[a.dataset.c], true); } });
    $('mudou').addEventListener('click', e => { const b = e.target.closest('[data-uf]'); if (b) so('f-uf', b.dataset.uf, ['f-sit', 'mudou']); });
    $('partidos').addEventListener('click', e => { const b = e.target.closest('[data-part]'); if (b) so('f-part', b.dataset.part); });
  }

  document.querySelectorAll('.copiar').forEach(b => b.addEventListener('click', async () => {
    const texto = (b.dataset.de ? $(b.dataset.de) : b.closest('figure').querySelector('pre')).textContent, antes = b.textContent;
    try { await navigator.clipboard.writeText(texto); b.textContent = 'Copiado'; } catch { b.textContent = 'Selecione e copie'; }
    setTimeout(() => { b.textContent = antes; }, 1800);
  }));

  function montar(d) {
    D = d;
    const t = i => d.textos[i];
    L = d.linhas.map(l => {
      const x = Object.fromEntries(d.campos.map((c, i) => [c, l[i]]));
      for (const c of ['situacao', 'prova', 'partido_fonte', 'partido_url', 'cand_cargo', 'cand_data']) x[c] = t(x[c]);
      x.fontes = x.fontes.map(f => [t(f[0]), f[1], t(f[2])]);
      x.saidas = (d.saidas[x.ibge] || []).map(l => { const s = Object.fromEntries(d.campos_saida.map((c, i) => [c, l[i]])); for (const c of ['motivo', 'fonte', 'url']) s[c] = t(s[c]); return s; });
      x.porque = x.saidas.length ? x.saidas[0].motivo : '';
      x.kc = limpo(x.municipio);
      x.kn = limpo(`${x.prefeito} ${x.urna}`);
      porIbge[x.ibge] = x;
      return x;
    });
    const opcoes = (id, vs) => $(id).insertAdjacentHTML('beforeend', vs.map(([v, r]) => `<option value="${esc(v)}">${esc(r)}</option>`).join(''));
    opcoes('f-uf', Object.entries(d.ufs).sort((a, b) => a[1].localeCompare(b[1], 'pt-BR')));
    opcoes('f-sit', Object.entries(conta(L, x => x.situacao)).sort((a, b) => b[1] - a[1]).map(([k]) => [k, k[0].toUpperCase() + k.slice(1)]));
    opcoes('f-part', Object.keys(conta(L, x => x.partido)).map(k => [k, partido(k)]).sort((a, b) => a[1].localeCompare(b[1], 'pt-BR')));
    opcoes('f-prova', [...Object.keys(PROVAS), CONFLITO].map(k => [k, k[0].toUpperCase() + k.slice(1)]));
    opcoes('f-saida', d.motivos.map(([k]) => [k, maiuscula(k)]));
    const u = new URLSearchParams(location.search);
    for (const k in NA_URL) if (u.get(k) && [...$(NA_URL[k]).options].some(o => o.value === u.get(k))) $(NA_URL[k]).value = u.get(k);
    const x = porIbge[u.get('cidade')];
    if (x) escolhida = x.ibge;
    ficha(x || L.filter(y => y.situacao === 'vice que assumiu').sort((a, b) => b.populacao - a.populacao)[0] || L[0]);
    barras();
    lista();
    ligar();
  }

  const junto = $('dados');
  (junto ? Promise.resolve(JSON.parse(junto.textContent)) : fetch('pagina/dados.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }))
    .then(montar)
    .catch(e => { console.error(e); $('ficha').innerHTML = '<p class="duvida">A base não carregou. Recarregue a página ou baixe os arquivos abaixo.</p>'; });
}
