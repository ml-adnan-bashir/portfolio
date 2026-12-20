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

  // The SegStream example uses the first three visits in Figure 3.
  const streamTopics = [
    {"id":"stream","group":0,"point":[511,80],"crop":[20,163,540,373],"area":[30,15,550,140],"topic":"Time series","title":"Several measurements arrive together","meaning":"Each line represents a different measurement. At every time step, we receive one value from each line. Together those values form a single observation.","example":"We look for a change in the joint pattern. The stream arrives without labels, and we do not know how many states it contains."},
    {"id":"return","group":0,"point":[527,266],"crop":[20,163,540,373],"area":[20,163,558,145],"topic":"A → B → A","title":"When A comes back","meaning":"A machine can run normally, switch to a different operating mode and then resume its earlier behavior. Here the two mint regions represent separate visits to the same state.","example":"We use A and B to explain the example. The method sees only the measurements. It has to discover that the third visit belongs with the first."},
    {"id":"boundaries","group":0,"point":[487,615],"crop":[20,295,545,372],"area":[20,308,550,356],"topic":"Change points","title":"Where does a new visit start?","meaning":"A change point marks the first sample of a new state. In this simulation, the first switch is from A to B at sample 267. B gives way to A at 481.","example":"There are three visits, two changes and only two distinct states. Finding the two boundaries alone does not tell us that A returned."},
    {"id":"causal","group":0,"point":[536,960],"crop":[8,676,545,345],"area":[18,676,560,350],"topic":"One sample at a time","title":"What can we know right now?","meaning":"At sample 485, we can use every observation through 485. Sample 486 is still in the future. This is what makes the decision causal.","example":"We start with empty memory and ID 0. With the ten-sample initialization in the paper, the first possible alarm is at sample 10, counting from zero. Earlier outputs stay on the record."},
    {"id":"detection","group":1,"point":[553,78],"crop":[24,165,542,403],"area":[12,15,580,143],"topic":"Change detection","title":"What counts as a change?","meaning":"We look for shifts in signal levels, the sizes of consecutive changes, and whether neighboring signals move together or in opposite directions.","example":"Each comparison uses a threshold learned from earlier observations. Evidence builds when unusually strong changes persist across overlapping windows. Once enough evidence accumulates, we refine the estimated start and issue an alarm."},
    {"id":"windows","group":1,"point":[508,614],"crop":[24,164,542,403],"area":[20,158,553,509],"topic":"Trailing windows","title":"Same data, three ways to compare it","meaning":"Each strip shows the same observations ending at the current sample. The peach section contains the latest 2, 4 or 8 samples. The blue section contains all earlier samples from the same visit.","example":"Short windows can reveal an abrupt shift. Longer ones give more evidence when measurements are noisy. The available widths keep doubling as the visit grows. The three widths here illustrate the rule."},
    {"id":"onset","group":1,"point":[216,960],"crop":[20,664,560,352],"area":[19,674,232,348],"topic":"Onset","title":"A returns at sample 481","meaning":"The flag marks the first sample of the returning state. We know this time from the simulation. The live method has to infer it from the measurements.","example":"At sample 486, the detector estimates that the change began at 481. That estimate tells us where to split the observations for learning and recognition."},
    {"id":"alarm","group":1,"point":[565,957],"crop":[20,664,560,352],"area":[251,674,343,348],"topic":"Alarm","title":"The alarm comes five samples later","meaning":"The bell marks sample 486, when the system announces the change. The delay is 486 − 481 = 5 sample intervals.","example":"By then six observations of the returning visit are available, including both endpoints. The output still says ID 1 for samples 481 through 485. ID 0 resumes at 486."},
    {"id":"memory","group":2,"point":[537,78],"crop":[13,159,560,441],"area":[15,14,566,142],"topic":"State memory","title":"Remembering a previous visit","meaning":"When an alarm arrives, we first close the visit that just ended and update its stored profile. We then compare the observed part of the new visit with eligible profiles.","example":"At 486, we learn from the completed B visit under ID 1. We exclude that departing ID from the immediate comparison. The profile for ID 0 is still available."},
    {"id":"probe","group":2,"point":[276,201],"crop":[12,162,552,433],"area":[11,157,304,400],"topic":"New visit","title":"How much of A can we see?","meaning":"A probe is the portion of the new visit we have observed so far. Here it contains just six samples, from 481 through 486.","example":"If the choice is close, we can check again after more data arrives. A confident decision stays in place until another alarm. A later correction changes only future output."},
    {"id":"profiles","group":2,"point":[557,199],"crop":[14,162,555,431],"area":[315,157,279,405],"topic":"Profiles","title":"What does a state remember?","meaning":"Each ID has a compact description of its past observations, a sample count and a measure of how much its visits vary. The first completed visit sets the scale for future comparisons.","example":"The check marks the matching profile. The minus sign marks the state we just left. We keep that profile in memory because it may return later."},
    {"id":"art","group":2,"point":[465,617],"crop":[14,164,554,433],"area":[24,571,546,101],"topic":"Fuzzy ART","title":"Reuse an ID or create one?","meaning":"We use a modified form of Fuzzy Adaptive Resonance Theory (ART) to compare the probe with stored profiles. A short or variable visit allows more uncertainty in the match.","example":"The best profile that passes the test supplies the ID. If none passes, we reserve a fresh ID for this visit. Here the new observations match the profile for ID 0."},
    {"id":"recovery","group":2,"point":[427,962],"crop":[22,692,561,324],"area":[20,674,564,350],"topic":"Same ID","title":"A gets its original ID back","meaning":"The live sequence is 0 → 1 → 0. It starts with ID 0 at sample 0, switches to ID 1 at 271 and restores ID 0 at 486.","example":"That is a successful return in this example. The next few visits show how even a correctly located change can lead to the wrong identity."}
  ];
  const visits = [
    ["A",0,"–",0,"–","A starts the stream","We begin with ID 0 and empty memory. The system sees the measurements without the letter A. There is no earlier state to recover."],
    ["B",267,271,1,"–","B gets a new ID","The detector locates the change at 267 and announces it at 271. We store the first A visit under ID 0. No other profile is eligible yet, so B gets ID 1."],
    ["A",481,486,0,"Hit","A recovers ID 0","The alarm arrives five samples after A returns. The six observations from 481 through 486 match A’s stored profile. We restore ID 0 at 486, leaving previous outputs intact."],
    ["C",660,663,1,"–","C inherits B’s ID","The detector finds the boundary correctly, but C is a new state. At 663, it receives ID 1, which already belongs to B. This merges two distinct states under one ID."],
    ["B",908,913,2,"Miss","B loses its original ID","B’s previous ID was 1. C has already used it during the intervening visit, and ID 1 is still active just before B returns. At 913 the system assigns ID 2. The strict return test fails."],
    ["C",1188,1193,1,"Hit","C gets ID 1 again","C recovers the ID from its earlier visit. The intervening B visit used ID 2, so this return passes the strict check. The earlier merge of B and C still matters when we assess the full recording."]
  ];
  const select = (s, node = root) => node.querySelector(s);
  const preview = select('.rm-original img');
  const switches = [...root.querySelectorAll('.rm-views button')];
  const overview = {art: select('[data-view="overview"]').dataset.image, fields, topics};
  const stream = {art: preview.getAttribute('src'), fields:['Time series','Change detection','State memory'], topics:streamTopics};
  let active = stream;
  let reading = stream;
  let visit = -1;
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
  const columns = stream.fields.map((field,i) => {
    const el = document.createElement('div');
    el.className = 'rm-column';
    el.setAttribute('role','group');
    el.setAttribute('aria-label',field);
    const img = new Image();
    img.alt = '';
    img.draggable = false;
    img.src = active.art;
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
  function showBoard(view) {
    active = view;
    switches.forEach(button => button.setAttribute('aria-pressed',
      String((button.dataset.view === 'segstream') === (view === stream))));
    columns.forEach((column,i) => {
      const img = select('img',column);
      img.src = view.art;
      column.replaceChildren(img);
      column.setAttribute('aria-label',view.fields[i]);
    });
    view.topics.forEach(t => putButton(t,t.area || areas[t.id]));
    if (view === overview) {
      const byId = new Map(topics.map(t => [t.id,t]));
      putButton(byId.get('files'),[372,221,228,310],true);
      for (const x of [178,354]) putButton(byId.get('change'),[x,272,46,240],true);
      putButton(byId.get('middleboxes'),[0,346,148,101],true);
    }
    select('.rm-image').href = view.art;
  }
  switches.forEach(btn => btn.onclick = () =>
    showBoard(btn.dataset.view === 'segstream' ? stream : overview));

  function updateNote(n, visitIndex = -1) {
    const list = reading.topics;
    index = (n+list.length) % list.length;
    visit = visitIndex;
    let t = list[index];
    if (visit >= 0) {
      const [state,onset,alarm,id,result,title,example] = visits[visit];
      const status = result === 'Hit' ? 'ID recovered' : result === 'Miss' ? 'ID missed' : 'First visit';
      select('.rm-field').textContent = 'SegStream · Simulated example';
      select('#rm-title').textContent = title;
      select('.rm-meaning').textContent = 'State '+state+' · Onset '+onset+' · Alarm '+alarm+' · ID '+id+' · '+status;
      select('.rm-example').textContent = example;
      select('.rm-position').textContent = 'Visit '+(visit+1)+' / '+visits.length;
      // Generic profile and A-B-A drawings would misrepresent the later visits.
      select('.rm-sample').hidden = true;
    } else {
      select('.rm-sample').hidden = false;
      const field = reading.fields[t.group];
      select('.rm-field').textContent = t.topic && t.topic !== field ? field+' · '+t.topic : field;
      select('#rm-title').textContent = t.title;
      select('.rm-meaning').textContent = t.meaning;
      select('.rm-example').textContent = t.example;
      select('.rm-position').textContent = (index+1)+' / '+list.length;
    }
    select('.rm-links').replaceChildren(...(t.links || []).map(key => {
      const [label,href] = sources[key];
      const a = document.createElement('a');
      a.href = href;
      a.textContent = label;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.setAttribute('aria-label',label+' (opens in a new tab)');
      return a;
    }));
    if (reading === stream) {
      const follow = document.createElement('button');
      follow.type = 'button';
      follow.textContent = visit < 0 ? 'Follow all six visits →' : '← Back to explanation';
      follow.onclick = () => { updateNote(index, visit < 0 ? 0 : -1); select('.rm-links button').focus(); };
      select('.rm-links').append(follow);
    }
    select('img',drawing).src = reading.art;
    const [x,y,w,h] = t.crop;
    drawing.style.aspectRatio = w+' / '+h;
    drawing.style.setProperty('--ratio', w/h);
    Object.assign(select('img',drawing).style,{
      width:percent(1800,w),left:percent(-600*t.group-x,w),top:percent(-y,h)
    });
    select('.rm-view').scrollTop = 0;
    note.scrollTop = 0;
  }

  function openNote(source, key) {
    const n = source.topics.findIndex(t => t.id === key);
    if (n < 0) return;
    reading = source;
    updateNote(n);
    reader.showModal();
  }
  board.addEventListener('click', e => {
    const hit = e.target.closest('button[data-detail]');
    if (hit) openNote(active,hit.dataset.detail);
  });
  // The introductory terms refer to the broad overview, whichever view is displayed.
  document.addEventListener('click', e => {
    const term = e.target.closest('.research-summary button[data-detail]');
    if (term) openNote(overview,term.dataset.detail);
  });
  function step(delta) {
    if (visit < 0) updateNote(index + delta);
    else updateNote(index, (visit + delta + visits.length) % visits.length);
  }
  select('.rm-prev').onclick = () => step(-1);
  select('.rm-next').onclick = () => step(1);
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

  showBoard(stream);
  select('.rm-original').hidden = true;
  select('.rm-interactive').hidden = false;
  root.classList.add('rm-ready');
})();
