/* The artwork has three 600 × 1040 columns. Each entry gives the placement of
   its marker, the crop used in the reader, and what the illustration means. */
(() => {
  'use strict';
  const root = document.getElementById('research-diagram');
  if (!root || !window.HTMLDialogElement?.prototype.showModal) return;

  const sources = {
    drum: ['DRUM · 2023 paper', 'pdfs/drum-paper.pdf'],
    seg: ['Change-point demo', 'research-apps/segstream/index.html'],
    sky: ['Girasol · 2021 paper', 'research/Girasol_2021.pdf'],
    forecast: ['OLinear forecasting demo', 'research-apps/olinear.html'],
    elections: ['Tracking Elections · 2018 paper', 'research/Tracking_Elections_2018.pdf'],
    bots: ['Bot Presence in Twitter · 2019 paper', 'research/Bot_Presence_in_Twitter_2019.pdf'],
    malware: ['Infect-Me-Not · 2016 paper', 'research/Infect-Me-Not_2016.pdf'],
    boxes: ['Middleboxes · RFC 3234', 'https://www.rfc-editor.org/rfc/rfc3234.html'],
    blocking: ['Web connectivity · OONI', 'https://ooni.org/nettest/web-connectivity/']
  };
  const fields = ['Machine learning', 'Social media', 'Cybersecurity'];
  const topics = [
    {
      id:'series', group:0, point:[514,52], crop:[15,134,554,379],
      title:'Multivariate time series',
      meaning:'A time series records how a measurement changes over time. When several measurements share a clock, we can study them together.',
      example:'Follow the three traces from left to right. Each wiggles on its own, but all three shift at about the same time. That shared change is easier to see when we line them up.',
      links:['drum','seg']
    },
    {
      id:'states', group:0, point:[523,220], crop:[25,135,540,380],
      title:'Recurring states',
      meaning:'A state is a pattern that lasts for a while. Recognizing a recurring state means giving a familiar pattern its original ID when it returns.',
      example:'Imagine walking, sitting down, then walking again. There are three stretches of activity but only two states. In SegStream, the goal is to recognize the last stretch as A again, using only what has arrived so far.',
      links:['seg']
    },
    {
      id:'learning', group:0, point:[568,372], crop:[25,272,543,246],
      title:'Unsupervised machine learning',
      meaning:'An unsupervised method looks for patterns in observations without being given a correct answer for each one.',
      example:'The method sees the three traces without the letters above them. It has to find where the signals change and decide which patterns look alike. A and B are names for those patterns.',
      links:['drum','seg']
    },
    {
      id:'change', group:0, point:[488,599], crop:[26,258,545,409],
      title:'Real-time change detection',
      meaning:'A change point marks a shift from one pattern to another. An online detector has to decide as measurements arrive, without seeing the future.',
      example:'The two dashed lines mark the boundaries between states. A detector may need several new readings before it can tell a lasting shift from a brief fluctuation. In DRUM, we track statistics of small chunks of incoming data to detect these shifts.',
      links:['drum','seg']
    },
    {
      id:'sky', group:0, point:[255,975], crop:[1,662,275,376],
      title:'Sky images and sunlight',
      meaning:'A sky image shows the clouds above a sensor. A simultaneous irradiance measurement tells us how much sunlight reaches the surface.',
      example:'In Girasol, we paired visible and infrared sky images with sunlight measurements. Matching them by time lets us study how a cloud passing in front of the sun changes the light reaching the ground.',
      links:['sky']
    },
    {
      id:'forecast', group:0, point:[552,968], crop:[270,675,319,363],
      title:'Time-series forecasting',
      meaning:'Forecasting uses observations up to the present to estimate what may happen next. The vertical line marks the present, and the dashed curve is one prediction.',
      example:'Suppose a cloud is moving toward the sun. How much sunlight will reach a solar panel in five minutes? Once those five minutes pass, we can compare our forecast with the sensor reading.',
      links:['forecast','sky']
    },
    {
      id:'graphs', group:1, point:[540,52], crop:[6,136,589,524],
      title:'Social media graphs',
      meaning:'A graph represents accounts as dots and relationships as lines. An arrow adds direction, which matters because one account can follow another without being followed back.',
      example:'The dark dot in the middle is one account. The six arrows point toward it. The surrounding links show how those followers also connect to the rest of the network.',
      links:['elections','bots']
    },
    {
      id:'followers', group:1, point:[558,179], crop:[8,138,583,442],
      title:'New followers',
      meaning:'A new follow adds a directed link to the graph. Keeping track of when links appear reveals changes that a final follower count hides.',
      example:'Two candidates might each gain 500 followers. One gains them gradually, the other in the hour after a debate. The totals match, but the timing raises different questions about what drew attention.',
      links:['elections']
    },
    {
      id:'connections', group:1, point:[450,608], crop:[8,135,578,530],
      title:'Connections and communities',
      meaning:'A community is a group of accounts with many links among them. A connection between groups can give a message a route from one audience to another.',
      example:'Look at the groups on either side of the central account. If both groups follow it, a post could reach both audiences. To learn whether the post actually spread, we would also need evidence such as reposts.',
      links:['elections']
    },
    {
      id:'elections', group:1, point:[320,978], crop:[6,671,352,369],
      title:'Tracking elections',
      meaning:'Election tracking follows how online attention changes over a campaign. A follow tells us that someone connected to a candidate’s account. It cannot tell us how they voted.',
      example:'During Ecuador’s 2017 presidential election, we tracked when accounts began following candidates. Comparing the first round with the runoff showed how the pattern of new connections changed.',
      links:['elections']
    },
    {
      id:'bots', group:1, point:[548,981], crop:[360,665,240,375],
      title:'Automated accounts',
      meaning:'A social bot is an account that software operates in part or in full. Several similar posts in quick succession are a clue worth checking. People can also repeat a message.',
      example:'During Ecuador’s 2017 election, we examined accounts flagged as bots that shared political content. The question was how those accounts participated in the conversation around the candidates.',
      links:['bots','elections']
    },
    {
      id:'security', group:2, point:[532,52], crop:[14,141,576,514],
      title:'Web security',
      meaning:'A web address, the network path to a server and the file a visitor receives are three different things we can study.',
      example:'A single address may lead to different files on separate visits. We can study what each file does. If a visit fails entirely, we can compare network paths to find where the request stopped.',
      links:['malware','blocking']
    },
    {
      id:'files', group:2, point:[540,164], crop:[14,135,576,400],
      title:'Different files',
      meaning:'The same web address can return different content on different visits. Two visitors might get different files because they use different devices or languages.',
      example:'The three sheets stand for three responses. We can compare the actual files and the circumstances of each visit. Finding a difference alone is too little evidence to call a file malicious.',
      links:['malware']
    },
    {
      id:'url', group:2, point:[349,243], crop:[14,135,576,400],
      title:'One URL',
      meaning:'A URL is the address a browser uses to request a resource. The server decides what to send back when the request arrives.',
      example:'Think of a download link that always serves the latest release. The address can stay the same for years while the file behind it changes. That is why a web study records the response as well as the address.',
      links:['malware']
    },
    {
      id:'malware', group:2, point:[465,604], crop:[12,135,580,533],
      title:'Web malware analysis',
      meaning:'Web malware analysis examines harmful content delivered through websites. It connects the file a visitor received with the site that delivered it.',
      example:'In Infect-Me-Not, we studied both sides of that relationship. Some sites had been created to distribute malware. Others were legitimate sites that someone had compromised.',
      links:['malware']
    },
    {
      id:'middleboxes', group:2, point:[280,973], crop:[8,674,580,366],
      title:'Middlebox detection',
      meaning:'A middlebox is a device or service along a network path that does more than forward packets. A proxy can cache a page, for example, and a firewall can filter traffic.',
      example:'The small boxes sit between the laptop and the server. Comparing what the laptop sent with what reached the server can reveal changes along the way. A middlebox can be present even when the page loads normally.',
      links:['boxes']
    },
    {
      id:'censorship', group:2, point:[562,968], crop:[10,696,579,343],
      title:'Internet censorship',
      meaning:'Internet censorship restricts access to information online. Measuring it requires distinguishing intentional blocking from ordinary network failures.',
      example:'The same site loads on the upper path and fails on the lower one. Comparing the address lookup, connection and page response across networks helps locate the difference. A single failed request cannot establish why it happened.',
      links:['blocking']
    }
  ];

  const byId = new Map(topics.map(t => [t.id,t]));
  const select = (s, node = root) => node.querySelector(s);
  const preview = select('.rm-original img');
  const art = preview.getAttribute('src');
  const full = select('.rm-full');
  const reader = select('.rm-reader');
  const frame = select('.rm-scroll');
  const board = select('.rm-board');
  const drawing = select('.rm-drawing');
  const note = select('.rm-copy');
  let index = 0;
  let zoom = 1;

  // Each button covers the drawn object, including its label. Shared boundaries
  // follow the underlying pen strokes, even when the columns reflow on phones.
  const areas = {
    series:[0,0,600,131], states:[0,131,600,141], learning:[0,272,600,240],
    change:[0,512,600,151], sky:[0,663,279,377], forecast:[279,663,321,377],
    graphs:[0,0,600,132], followers:[0,132,600,184], connections:[0,316,600,346],
    elections:[0,662,361,378], bots:[361,662,239,378],
    security:[0,0,600,130], files:[0,130,600,91], url:[0,221,372,310],
    malware:[0,531,600,133], middleboxes:[0,664,306,376], censorship:[306,664,294,376]
  };
  const percent = (v,total) => (100*v/total) + '%';
  const columns = fields.map((field,i) => {
    const el = document.createElement('div');
    el.className = 'rm-column';
    el.setAttribute('role','group');
    el.setAttribute('aria-label',field);
    const img = new Image();
    img.alt = '';
    img.draggable = false;
    img.src = art;
    img.style.left = (-i*100) + '%';
    el.append(img);
    board.append(el);
    return el;
  });

  function putButton(t, rect, duplicate = false) {
    const [x,y,w,h] = rect;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'rm-area';
    button.setAttribute('aria-label', t.title);
    button.setAttribute('aria-haspopup', 'dialog');
    button.dataset.detail = t.id;
    Object.assign(button.style, {
      left:percent(x,600),top:percent(y,1040),width:percent(w,600),height:percent(h,1040)
    });
    if (duplicate) {
      button.tabIndex = -1;
      button.setAttribute('aria-hidden','true');
    } else if (t.point) {
      const pin = document.createElement('span');
      pin.className = 'rm-mark';
      pin.style.left = percent(t.point[0]-x,w);
      pin.style.top = percent(t.point[1]-y,h);
      button.append(pin);
    }
    columns[t.group].append(button);
  }
  topics.forEach(t => putButton(t,areas[t.id]));
  // The page icons share a meaning with the handwritten caption above them.
  putButton(byId.get('files'),[372,221,228,310],true);
  for (const x of [178,354]) putButton(byId.get('change'),[x,272,46,240],true);
  putButton(byId.get('middleboxes'),[0,346,148,101],true);

  function updateNote(n) {
    index = (n+topics.length) % topics.length;
    const t = topics[index];
    select('.rm-field').textContent = fields[t.group];
    select('#rm-title').textContent = t.title;
    select('.rm-meaning').textContent = t.meaning;
    select('.rm-example').textContent = t.example;
    select('.rm-position').textContent = (index+1)+' / '+topics.length;
    select('.rm-links').replaceChildren(...t.links.map(key => {
      const [label,href] = sources[key];
      const a = document.createElement('a');
      a.href = href;
      a.textContent = label;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.setAttribute('aria-label',label+' (opens in a new tab)');
      return a;
    }));
    const [x,y,w,h] = t.crop;
    drawing.style.aspectRatio = w+' / '+h;
    drawing.style.setProperty('--ratio', w/h);
    Object.assign(select('img',drawing).style,{
      width:percent(1800,w),left:percent(-600*t.group-x,w),top:percent(-y,h)
    });
    select('.rm-view').scrollTop = 0;
    note.scrollTop = 0;
  }

  function openNote(key) {
    updateNote(topics.indexOf(byId.get(key)));
    reader.showModal();
  }
  select('img',drawing).src = art;
  board.addEventListener('click', e => {
    const hit = e.target.closest('button[data-detail]');
    if (hit) openNote(hit.dataset.detail);
  });
  // The site moves each page introduction into the shared header on navigation.
  document.addEventListener('click', e => {
    const term = e.target.closest('.research-summary button[data-detail]');
    if (term && byId.has(term.dataset.detail)) openNote(term.dataset.detail);
  });
  select('.rm-prev').onclick = () => updateNote(index-1);
  select('.rm-next').onclick = () => updateNote(index+1);
  reader.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      updateNote(index+(e.key === 'ArrowRight' ? 1 : -1));
    }
  });

  const dock = select('.rm-dock');
  const plus = select('.rm-plus');
  const minus = select('.rm-minus');
  const fit = select('.rm-fit');
  function scale(next, reset=false) {
    const cx = (frame.scrollLeft + frame.clientWidth / 2) / frame.scrollWidth;
    const cy = (frame.scrollTop + frame.clientHeight / 2) / frame.scrollHeight;
    zoom = Math.max(.5,Math.min(3,next));
    board.style.width = percent(zoom,1);
    plus.disabled = zoom >= 3;
    minus.disabled = zoom <= .5;
    fit.textContent = Math.round(zoom*100)+'%';
    frame.scrollLeft = reset ? 0 : cx * frame.scrollWidth - frame.clientWidth / 2;
    frame.scrollTop = reset ? 0 : cy * frame.scrollHeight - frame.clientHeight / 2;
  }
  select('.rm-open').onclick = () => {
    dock.style.height = board.offsetHeight+'px';
    frame.append(board);
    full.showModal();
    scale(innerWidth < 500 ? 1.25 : 1,true);
  };
  plus.onclick = () => scale(zoom+.25);
  minus.onclick = () => scale(zoom-.25);
  fit.onclick = () => scale(1,true);
  full.addEventListener('close', () => {
    board.style.removeProperty('width');
    dock.append(board);
    dock.style.removeProperty('height');
  });
  for (const modal of [full,reader]) {
    select('.rm-close',modal).onclick = () => modal.close();
    modal.addEventListener('click', e => {
      const b = modal.getBoundingClientRect();
      if (e.target === modal && (e.clientX < b.left || e.clientX > b.right ||
          e.clientY < b.top || e.clientY > b.bottom)) modal.close();
    });
  }
  window.addEventListener('hashchange', () => {
    if (reader.open) reader.close();
    if (full.open) full.close();
  });

  select('.rm-image').href = art;
  select('.rm-original').hidden = true;
  select('.rm-interactive').hidden = false;
  root.classList.add('rm-ready');
})();
