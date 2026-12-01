/**
 * THE SCRIPT — "Beyond the Single-Family Office: A Blueprint for Managing
 * $5M–$50M Portfolios Through Virtual Structures, Co-Investing, and
 * Governance." The complete script, structured as chapters → beats. Every
 * beat carries the exact voiceover text (verbatim from
 * Family_Office_Playbook_SCRIPT.md) plus the on-screen scene direction.
 *
 * STRUCTURE: cold open + 7 chapters + close = 9 chapters on the timeline
 * (the end screen rides the close's last beat).
 */

export interface BeatSpec {
  /** Voiceover text (verbatim from the script) */
  vo: string;
  /** ms of silence after this beat */
  pauseAfter?: number;
  /** scene props; `sceneKey` groups consecutive beats into one continuous scene */
  scene: { type: string; sceneKey: string; [k: string]: unknown };
  /** per-beat vocal direction (TTS rate/pitch offsets) */
  voStyle?: 'calm' | 'neutral' | 'urgent' | 'reveal' | 'quote';
  /** a different Edge voice for this beat */
  voice?: string;
  /** duck the BGM to near-silence just before this beat's payoff line */
  dropOut?: boolean;
}

export interface ChapterSpec {
  id: string;
  title: string;
  beats: BeatSpec[];
}

const P = (type: string, sceneKey: string, props: Record<string, unknown> = {}) => ({
  type,
  sceneKey,
  ...props,
});

export const SCRIPT: ChapterSpec[] = [
  // ─────────────────────────────────────────────────────────────────────────────
  // THE COLD OPEN — THE TWO NUMBERS (0:00–1:10)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'open',
    title: 'The two numbers',
    beats: [
      {
        vo:
          'In March 2021, a firm called Archegos Capital lost roughly twenty billion dollars in about forty-eight hours. It was, at the time, one of the fastest destructions of private wealth ever recorded. Most coverage called it a hedge fund implosion. It wasn\u2019t. Archegos was a family office — a single-family office, managing one man\u2019s money.',
        pauseAfter: 700,
        voStyle: 'urgent',
        scene: P('archegosFall', 'open-archegos', {
          big: '$20,000,000,000',
          label: 'gone in 48 hours · March 2021',
          source: 'U.S. DOJ · Archegos',
        }),
      },
      {
        vo:
          'Now hold that next to a second number. According to the 2025 RBC and Campden Wealth report, the average North American family office sits on two billion dollars of family wealth, and nearly a third of the average portfolio — twenty-nine percent — is held in private markets.',
        pauseAfter: 600,
        scene: P('splitNumbers', 'open-two', {
          mode: 'vs',
          cornerNote: 'sources for every stat in this video are linked below',
          stats: [
            { big: '$2.0B', label: 'average NA family office · family wealth', tone: 'up' },
            { big: '29%', label: 'of the average portfolio · private markets', tone: 'gold' },
          ],
        }),
      },
      {
        vo:
          'Same label. Two completely different realities. And between them sits the question almost nobody answers honestly: at what number does a family office actually make sense — and if you\u2019re below that number, what do you build instead?',
        pauseAfter: 650,
        voStyle: 'reveal',
        dropOut: true,
        scene: P('bigText', 'open-question', {
          lines: ['SAME LABEL.', 'TWO DIFFERENT REALITIES.'],
        }),
      },
      {
        vo:
          'Because here\u2019s the uncomfortable part. If you\u2019ve sold a business, or you\u2019re sitting on five, twenty, fifty million dollars, you are being marketed to by an industry designed for people ten times your size. And the default advice — \u201cyou should set up a family office\u201d — is, for most people watching this, financially destructive.',
        pauseAfter: 700,
        scene: P('host', 'open-host', {
          stage: 'spot',
          gesture: 'present',
          expression: 'serious',
          entrance: 'walk',
          // F02/F04 (report 2.1): authored headline + sub + kicker — no
          // first-film defaults, no VO-derived orphan wraps.
          kicker: 'THE PRIVATE LEDGER · EPISODE 02',
          headline: 'The uncomfortable\npart.',
          sub: 'If you\u2019ve sold a business — this is about you.',
        }),
      },
      {
        vo:
          'In the next twenty minutes I\u2019m going to give you three things: the real cost math, from J.P. Morgan\u2019s own survey data. The structures that actually work between five and fifty million. And the governance framework that separates families who keep wealth from families who merely had it — including why the most-quoted statistic in this entire industry deserves far more skepticism than it gets.',
        pauseAfter: 800,
        voStyle: 'calm',
        scene: P('agendaStack', 'open-agenda', {
          title: 'THE NEXT 20 MINUTES',
          items: [
            { n: '01', text: 'the real cost math — J.P. Morgan survey data', tone: 'down' },
            { n: '02', text: 'the structures that work · $5M–$50M', tone: 'up' },
            { n: '03', text: 'the governance framework that keeps wealth', tone: 'gold' },
          ],
          kicker: '+ why the most-quoted statistic deserves skepticism',
        }),
      },
      {
        vo: 'Let\u2019s start with what a family office actually is. Because it\u2019s not what most people think.',
        pauseAfter: 550,
        scene: P('host', 'open-lead', {
          stage: 'chartstand',
          gesture: 'leanIn',
          expression: 'curious',
          kicker: 'THE PRIVATE LEDGER · CH 01',
          headline: 'First: what a family\u2019s\noffice actually is.',
          sub: 'It is not what most people think it is.',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 1 — IT'S NOT A PORTFOLIO. IT'S A COMPANY. (1:10–3:30)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch1',
    title: 'It\u2019s not a portfolio. It\u2019s a company.',
    beats: [
      {
        vo:
          'A family office is not an investment strategy. It is not a fund. It is a private operating company whose only client is one family — or in the multi-family model, a small group of families.',
        pauseAfter: 600,
        scene: P('companyReframe', 'c1-company', {
          big: 'A PRIVATE OPERATING COMPANY',
          sub: 'whose only client is one family',
        }),
      },
      {
        vo:
          'And like any company, it has payroll, systems, compliance, and overhead. That single reframe explains everything that follows.',
        pauseAfter: 650,
        scene: P('orgChart', 'c1-org', {
          title: 'LIKE ANY COMPANY',
          boxes: ['payroll', 'systems', 'compliance', 'overhead'],
        }),
      },
      {
        vo:
          'In the United States, the definition is actually written into law. Under SEC Rule 202(a)(11)(G)-1, a genuine single-family office is excluded from investment-adviser registration only if it meets three conditions: it serves only family clients, it\u2019s wholly owned by family clients and exclusively controlled by family members, and it does not hold itself out to the public as an investment adviser.',
        pauseAfter: 700,
        scene: P('secChecklist', 'c1-sec', {
          source: 'SEC Rule 202(a)(11)(G)-1 — the legal definition, not marketing',
          items: [
            { n: '1', text: 'serves only family clients' },
            { n: '2', text: 'wholly owned & exclusively controlled by family members' },
            { n: '3', text: 'does not hold itself out to the public as an adviser' },
          ],
        }),
      },
      {
        vo:
          'Notice what that rule implies. The moment you serve a second, unrelated family, you\u2019re no longer a single-family office — you\u2019re a regulated advisory business. That\u2019s the legal boundary between the two models we\u2019re comparing today.',
        pauseAfter: 600,
        voStyle: 'reveal',
        scene: P('boundaryLine', 'c1-boundary', {
          leftLabel: 'SFO',
          leftSub: 'one family',
          rightLabel: 'MFO / RIA',
          rightSub: 'regulated advisory business',
          caption: 'serve a second, unrelated family → you cross the line',
        }),
      },
      {
        vo:
          'What does the office actually do? Four jobs. One: investment management — asset allocation, manager selection, direct deals. Two: the financial plumbing — consolidated reporting across banks and custodians, tax coordination, bill pay, entity administration. Three: risk and legacy — insurance, estate structures, cybersecurity, philanthropy. Four: family governance — succession, next-generation education, decision rights.',
        pauseAfter: 700,
        scene: P('fourJobs', 'c1-jobs', {
          jobs: [
            { n: '01', title: 'Investment management', sub: 'allocation · manager selection · direct deals', tone: 'up' },
            { n: '02', title: 'Financial plumbing', sub: 'consolidated reporting · tax · bill pay · entities', tone: 'up' },
            { n: '03', title: 'Risk & legacy', sub: 'insurance · estates · cybersecurity · philanthropy', tone: 'gold' },
            { n: '04', title: 'Family governance', sub: 'succession · next-gen education · decision rights', tone: 'gold' },
          ],
        }),
      },
      {
        vo:
          'Jobs two through four are where the value quietly lives. And they\u2019re exactly the jobs a normal wealth manager doesn\u2019t do.',
        pauseAfter: 650,
        voStyle: 'calm',
        scene: P('valueGap', 'c1-value', {
          leftTitle: 'A normal wealth manager',
          leftItems: ['job 1: investments'],
          rightTitle: 'The family office',
          rightItems: ['jobs 2–4: plumbing · risk · governance'],
          kicker: 'the value quietly lives in jobs 2–4',
        }),
      },
      {
        vo:
          'But here\u2019s the catch the brochures skip: to do those four jobs properly, you need people. And people are the cost that breaks the model at smaller scale.',
        pauseAfter: 750,
        dropOut: true,
        scene: P('bigText', 'c1-catch', {
          lines: ['PEOPLE ARE THE COST', 'THAT BREAKS THE MODEL.'],
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 2 — THE COST MATH NOBODY SHOWS YOU (3:30–7:00)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch2',
    title: 'The cost math nobody shows you',
    beats: [
      {
        vo:
          'J.P. Morgan\u2019s 2026 Global Family Office Report surveyed offices across the wealth spectrum and published average annual operating costs by size. These are the numbers to memorize:',
        pauseAfter: 650,
        scene: P('costTable', 'c2-table', {
          title: 'Average annual operating cost',
          source: 'J.P. Morgan · 2026 Global Family Office Report',
          hold: true,
          rows: [
            { aum: '$250M or less', cost: '$0.9M', note: 'the first row — read it again', tone: 'down' },
            { aum: '$250M–$500M', cost: '$1.7M', tone: 'down' },
            { aum: '$501M–$999M', cost: '$3.3M', tone: 'down' },
            { aum: '$1 billion+', cost: '$6.6M', tone: 'down' },
          ],
        }),
      },
      {
        vo:
          'Read the first row again. The average office managing two hundred fifty million or less spends nine hundred thousand dollars a year — just to exist. That\u2019s before a single external management fee, before fund fees, before performance fees.',
        pauseAfter: 800,
        dropOut: true,
        scene: P('statCards', 'c2-firstrow', {
          title: 'Just to exist',
          source: 'J.P. Morgan · 2026',
          cards: [
            { big: '$0.9M', label: 'average annual cost · offices ≤$250M — before a single external fee', tone: 'down' },
            { big: '+$0', label: 'external fees · fund fees · performance fees stack on top', tone: 'gold' },
          ],
        }),
      },
      {
        vo:
          'Now run it at fifty million. Nine hundred thousand on fifty million is 1.8% per year in pure overhead. At twenty million, it\u2019s 4.5%. At five million, the arithmetic disqualifies itself.',
        pauseAfter: 750,
        scene: P('costCurve', 'c2-curve', {
          title: 'Operating cost as % of assets',
          source: 'derived · J.P. Morgan 2026',
          points: [
            [5, 18.0], [10, 9.0], [20, 4.5], [50, 1.8], [100, 0.9], [150, 0.7], [250, 0.68], [500, 0.66], [1000, 0.66],
          ],
          marks: [
            { at: 50, label: '$50M · 1.8%', tone: 'down' },
            { at: 100, label: '$100M · ~0.9%', tone: 'gold' },
            { at: 250, label: '$250M · <0.7%', tone: 'up' },
          ],
          band: { from: 0.5, to: 0.75, label: 'the efficiency zone' },
          yLabel: '% of AUM per year',
          xLabel: 'portfolio size ($M)',
        }),
      },
      {
        vo:
          'And industry cost studies consistently find that sixty to seventy percent of that budget is personnel — the CIO, the controller, the analysts, the administrator. These are fixed costs. They do not shrink because your portfolio had a bad year. A family office is a fixed short position on your own returns that you can\u2019t close.',
        pauseAfter: 750,
        voStyle: 'reveal',
        dropOut: true,
        scene: P('personnelBar', 'c2-personnel', {
          title: 'Where the budget goes',
          source: 'industry cost studies',
          pct: 65,
          pctLabel: '60–70% personnel',
          items: ['CIO', 'controller', 'analysts', 'administrator'],
          kicker: 'fixed costs — they don\u2019t shrink in a bad year',
        }),
      },
      {
        vo:
          'This is why the honest threshold in the research is not one number — it\u2019s a range. Around one hundred million, a lean office enters the competitive zone at roughly 0.9% of assets. Somewhere between one hundred fifty and two hundred fifty million, operating costs compress below about 0.7% and the structure starts paying for itself. Above two hundred fifty million, it\u2019s genuinely efficient — Campden\u2019s data shows offices above a billion running at roughly 35 basis points.',
        pauseAfter: 800,
        scene: P('thresholdZones', 'c2-zones', {
          title: 'The honest threshold is a range',
          zones: [
            { label: 'entry', range: '~$100M', note: 'lean office · ~0.9%', tone: 'muted' },
            { label: 'efficiency', range: '$150M–$250M', note: 'below 0.7% · pays for itself', tone: 'up' },
            { label: 'clearly efficient', range: '$250M+', note: '>$1B runs at ~35 bps', tone: 'gold' },
          ],
          source: 'J.P. Morgan · Campden / RBC',
        }),
      },
      {
        vo:
          'So when someone tells you \u201csingle-family offices usually start at a hundred million\u201d — that\u2019s the floor for considering one, not the point where one is obviously right.',
        pauseAfter: 700,
        scene: P('stampCard', 'c2-stamp', {
          stamp: 'THE FLOOR ≠ OBVIOUSLY RIGHT',
          sub: '\u201cstarts at $100M\u201d = the floor for considering one',
        }),
      },
      {
        vo:
          'Now — in fairness, and this channel doesn\u2019t do one-sided arguments — there is a real case for paying that premium. Because the alternative has a hidden cost too.',
        pauseAfter: 550,
        scene: P('host', 'c2-fair', {
          stage: 'spot',
          gesture: 'openPalm',
          expression: 'warm',
          kicker: 'THE PRIVATE LEDGER · CH 02',
          headline: 'In fairness: the case\nFOR the premium.',
          sub: 'This channel doesn\u2019t do one-sided arguments.',
        }),
      },
      {
        vo:
          'Practitioners call it the fragmentation tax: wealth scattered across three banks, two advisors, an accountant who never talks to the lawyer, and nobody holding the consolidated picture. Industry estimates put the drag at roughly half a percent to two percent a year — duplicated fees, missed tax coordination, unmanaged overlap, contradictory advice. And I want to be precise with you: that range is a practitioner estimate, not an audited statistic. But directionally, anyone who has watched five advisors give five different answers understands the mechanism.',
        pauseAfter: 800,
        scene: P('fragmentationTax', 'c2-frag', {
          title: 'THE FRAGMENTATION TAX',
          nodes: ['3 banks', '2 advisors', '1 accountant', '1 lawyer'],
          center: 'nobody holds the consolidated picture',
          drag: '0.5% – 2% per year',
          kicker: 'a practitioner estimate — not an audited statistic',
        }),
      },
      {
        vo:
          'So the real equation is not \u201cfamily office versus free.\u201d It\u2019s: does the cost of the office come in below the fragmentation tax it eliminates? At five hundred million, usually yes. At fifty million, almost never — if you\u2019re building the fully-staffed version.',
        pauseAfter: 800,
        voStyle: 'reveal',
        scene: P('scaleBalance', 'c2-balance', {
          leftLabel: 'cost of the office',
          leftValue: '$0.9M+',
          rightLabel: 'fragmentation tax',
          rightValue: '0.5–2.0%',
          verdict500: 'at $500M — usually YES',
          verdict50: 'at $50M — almost never',
        }),
      },
      {
        vo:
          'Which raises the obvious question: what if you don\u2019t build the full version? That\u2019s where this video gets useful. But first, one historical detail most people in this industry don\u2019t know — and it changes how you should think about the whole debate.',
        pauseAfter: 750,
        scene: P('host', 'c2-cliff', {
          stage: 'kflip',
          gesture: 'leanIn',
          expression: 'curious',
          kicker: 'THE PRIVATE LEDGER · CH 02',
          headline: 'What if you don\u2019t build\nthe full version?',
          sub: 'That question is the whole rest of this video.',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 3 — THE PHIPPS FAMILY ALREADY RAN THIS EXPERIMENT (7:00–9:00)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch3',
    title: 'The Phipps family already ran this experiment',
    beats: [
      {
        vo:
          'In 1907, Henry Phipps Jr. — Andrew Carnegie\u2019s partner in Carnegie Steel — set up Bessemer Trust to manage the Phipps family fortune. One of the original American single-family offices.',
        pauseAfter: 650,
        scene: P('bessemerTimeline', 'c3-timeline', {
          focus: 1907,
        }),
      },
      {
        vo:
          'Sixty-seven years later, in 1974, the Phipps family did something telling: they opened Bessemer\u2019s infrastructure to other wealthy families. It became a multi-family office — which it remains today.',
        pauseAfter: 700,
        voStyle: 'reveal',
        scene: P('bessemerTimeline', 'c3-timeline', {
          focus: 1974,
        }),
      },
      {
        vo:
          'Think about what that means. A family with Carnegie-steel money — one of the great fortunes of the American industrial age — concluded that sharing the infrastructure was better than owning it alone. The multi-family office wasn\u2019t invented as a budget product for smaller families. It was pioneered by exactly the people you\u2019d assume would never need one.',
        pauseAfter: 800,
        dropOut: true,
        scene: P('bigText', 'c3-lesson', {
          lines: ['EVEN THE ORIGINAL', 'DIDN\u2019T STAY SINGLE.'],
        }),
      },
      {
        vo:
          'So let\u2019s define the model properly. A multi-family office pools staff, systems, and compliance across multiple client families — typically anywhere from ten to two hundred. Fees generally run about 0.5% to 1.5% of assets. You get institutional-grade reporting, tax coordination, and access to private-market deal flow, at a fraction of the standalone cost.',
        pauseAfter: 750,
        scene: P('mfoModel', 'c3-mfo', {
          title: 'THE MULTI-FAMILY OFFICE',
          stats: [
            { big: '10–200', label: 'client families', tone: 'up' },
            { big: '0.5–1.5%', label: 'of assets · typical fees', tone: 'gold' },
          ],
          gets: ['institutional-grade reporting', 'tax coordination', 'private-market deal flow'],
          kicker: 'at a fraction of the standalone cost',
        }),
      },
      {
        vo:
          'The trade-offs are real, and I\u2019ll name them. One: your family shares attention with other clients — you are not the only principal. Two: customization is bounded by the platform. Three — and this is the one to diligence hardest — some MFOs earn revenue from product placement on top of advisory fees. So ask any MFO one question before anything else: \u201cShow me every way your firm gets paid on my assets.\u201d If the answer takes more than one sentence, keep asking.',
        pauseAfter: 850,
        scene: P('tradeoffList', 'c3-tradeoffs', {
          title: 'The trade-offs are real',
          items: [
            { n: '1', text: 'you share attention — you are not the only principal', tone: 'down' },
            { n: '2', text: 'customization is bounded by the platform', tone: 'down' },
            { n: '3', text: 'some MFOs earn product-placement revenue on top of fees', tone: 'down', bold: true },
          ],
          kicker: '\u201cShow me every way your firm gets paid on my assets.\u201d',
          kickerTone: 'gold',
        }),
      },
      {
        vo:
          'But the MFO isn\u2019t the only alternative. There\u2019s a third structure that has quietly become the default for the five-to-fifty-million bracket — and it didn\u2019t exist in meaningful form fifteen years ago.',
        pauseAfter: 700,
        scene: P('host', 'c3-bridge', {
          stage: 'spot',
          gesture: 'pointR',
          expression: 'curious',
          kicker: 'THE PRIVATE LEDGER · CH 04',
          headline: 'The MFO isn\u2019t the\nonly alternative.',
          sub: 'A third structure quietly became the default.',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 4 — THE VIRTUAL FAMILY OFFICE (9:00–12:00)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch4',
    title: 'The virtual family office',
    beats: [
      {
        vo:
          'The virtual family office — VFO — is the family office deconstructed into its functions and reassembled without the payroll.',
        pauseAfter: 650,
        voStyle: 'reveal',
        scene: P('vfoAssembly', 'c4-vfo', {
          title: 'THE VIRTUAL FAMILY OFFICE',
        }),
      },
      {
        vo:
          'Instead of employing a CIO, a controller, and an administrator, you retain independent specialists — an investment advisor, an estate attorney, a tax accountant — and coordinate them through one quarterback: either yourself, or a dedicated professional. The nervous system is software: consolidation platforms like Addepar, Masttro, or Kubera aggregate every account, entity, and asset into a single real-time balance sheet.',
        pauseAfter: 750,
        scene: P('vfoNetwork', 'c4-network', {
          title: 'RETAIN · DON\u2019T EMPLOY',
          specialists: ['investment advisor', 'estate attorney', 'tax accountant'],
          quarterback: 'THE QUARTERBACK',
          qbSub: 'you, or a dedicated professional',
          software: ['Addepar', 'Masttro', 'Kubera'],
          softwareLabel: 'the nervous system is software',
        }),
      },
      {
        vo:
          'That technology layer matters more than it sounds. The RBC/Campden data shows family offices replacing manual reporting with automated tools at speed — adoption jumped from 46% in 2024 to 69% in 2025. The same category of tooling a billion-dollar office uses is now available to a twenty-million-dollar family for a software subscription. That is the structural change that makes the VFO possible.',
        pauseAfter: 800,
        scene: P('adoptionJump', 'c4-adoption', {
          title: 'Automated reporting adoption',
          source: 'RBC / Campden Wealth · NA Family Office Report',
          from: { label: '2024', pct: 46 },
          to: { label: '2025', pct: 69 },
          kicker: 'the same tooling, for a software subscription',
        }),
      },
      {
        vo:
          'Here\u2019s the ladder, by asset level — and this is the framework to save this video for:',
        pauseAfter: 550,
        scene: P('host', 'c4-ladder-lead', {
          stage: 'chartstand',
          gesture: 'present',
          expression: 'warm',
          kicker: 'THE PRIVATE LEDGER · CH 04',
          headline: 'The ladder, by\nasset level.',
          sub: 'The framework to save this video for.',
        }),
      },
      {
        vo:
          'Tier one — five to fifteen million: the coordinated advisor network. You are the quarterback. Five to ten hours a month of your time. You keep your existing specialists but impose one consolidated report and one annual all-hands review. All-in cost: roughly 0.5% to 0.8% of assets. What you\u2019re buying is coordination, not staff.',
        pauseAfter: 750,
        scene: P('decisionLadder', 'c4-ladder', {
          focus: 1,
        }),
      },
      {
        vo:
          'Tier two — fifteen to fifty million: the professionally coordinated VFO. You hire the quarterback — a dedicated coordinator or firm that runs the advisor network, owns the reporting, and manages the calendar of decisions. Your time drops to two to five hours a month. Cost: roughly 0.6% to 1.25%.',
        pauseAfter: 750,
        scene: P('decisionLadder', 'c4-ladder', {
          focus: 2,
        }),
      },
      {
        vo:
          'Tier three — fifty to a hundred million: the lean single-family office. A fractional senior professional — call it a chief of staff for wealth — plus outsourced functions. You\u2019re now genuinely operating an office, just without full-time employees. Cost: roughly 0.75% to 1.5%. And this is the tier where the MFO comparison gets serious, because a good MFO may deliver more infrastructure for less.',
        pauseAfter: 800,
        scene: P('decisionLadder', 'c4-ladder', {
          focus: 3,
        }),
      },
      {
        vo:
          'Tier four — a hundred million to two hundred fifty million and beyond: the real SFO conversation. Now the J.P. Morgan math from chapter two starts working in your favor, and the question becomes about control and complexity, not survival.',
        pauseAfter: 800,
        scene: P('decisionLadder', 'c4-ladder', {
          focus: 4,
        }),
      },
      {
        vo:
          'Notice what the ladder is really saying. The family office is not a status you unlock at a number. It\u2019s a set of functions you buy in the cheapest combination that covers your complexity.',
        pauseAfter: 750,
        voStyle: 'reveal',
        dropOut: true,
        scene: P('bigText', 'c4-ladder-truth', {
          lines: ['NOT A STATUS YOU UNLOCK.', 'A SET OF FUNCTIONS YOU BUY.'],
        }),
      },
      {
        vo:
          'A founder with eight million in one brokerage account needs less office than a family with eight million across three countries, two trusts, and an operating business. Complexity — not net worth — is the true pricing variable.',
        pauseAfter: 700,
        scene: P('complexityVs', 'c4-complexity', {
          leftTitle: 'FOUNDER A · $8M',
          leftItems: ['one brokerage account'],
          rightTitle: 'FAMILY B · $8M',
          rightItems: ['three countries', 'two trusts', 'an operating business'],
          kicker: 'complexity — not net worth — is the pricing variable',
        }),
      },
      {
        vo:
          'And once you have the structure, there\u2019s one investment mechanism these lean offices increasingly use to compete with the giants. It\u2019s also the mechanism most likely to hurt an unprepared family. Let\u2019s talk about co-investing.',
        pauseAfter: 700,
        scene: P('host', 'c4-bridge', {
          stage: 'kflip',
          gesture: 'leanIn',
          expression: 'serious',
          kicker: 'THE PRIVATE LEDGER · CH 05',
          headline: 'One mechanism lean\noffices increasingly use.',
          sub: 'Co-investing — and its fine print.',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 5 — CO-INVESTING: THE FEE ESCAPE HATCH, AND ITS TRAPDOOR (12:00–15:30)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch5',
    title: 'Co-investing: the fee escape hatch, and its trapdoor',
    beats: [
      {
        vo:
          'A co-investment is a direct stake in a specific company or asset, alongside a lead sponsor — usually a private equity fund manager — outside the fund\u2019s fee structure. Instead of paying two-and-twenty on a blind pool, co-invested capital frequently carries zero management fee and zero carried interest on that deal.',
        pauseAfter: 750,
        scene: P('coinvestDef', 'c5-def', {
          leftTitle: 'THE FUND',
          leftItems: ['2% management fee', '20% carried interest', 'a blind pool'],
          rightTitle: 'THE CO-INVESTMENT',
          rightItems: ['0% management fee', '0% carry — frequently', 'a specific company, alongside the sponsor'],
        }),
      },
      {
        vo:
          'That\u2019s why family offices have piled in. Citi\u2019s 2025 survey found 70% of family offices engaged in direct investing. And the newest RBC/Campden data shows the shift accelerating: direct investments now average 45% of the private-markets book — ahead of fund commitments at 36%. The family office world is moving from buying funds to buying deals.',
        pauseAfter: 800,
        scene: P('directShift', 'c5-shift', {
          title: 'The private-markets book',
          source: 'Citi 2025 · RBC / Campden 2026',
          bars: [
            { label: 'direct investments', pct: 45, tone: 'up' },
            { label: 'fund commitments', pct: 36, tone: 'muted' },
          ],
          stat: { big: '70%', label: 'of family offices invest directly · Citi 2025', tone: 'gold' },
          kicker: 'from buying funds to buying deals',
        }),
      },
      {
        vo:
          'Mechanically, most co-investments run through a special purpose vehicle — an SPV, typically an LLC or limited partnership created for that one transaction. It ring-fences the risk: if the deal fails, losses are contained inside the vehicle. It pools co-investors into one line on the cap table. And it carries its own formation, legal, and administration costs — which are real, and which small tickets can\u2019t amortize.',
        pauseAfter: 800,
        scene: P('spvRingfence', 'c5-spv', {
          title: 'THE SPV — SPECIAL PURPOSE VEHICLE',
          inside: 'the deal\u2019s losses stay inside',
          outside: 'your other assets stay outside',
          costs: 'formation · legal · administration — real costs, fixed',
          kicker: 'small tickets can\u2019t amortize them',
        }),
      },
      {
        vo:
          'There are three ways to play, and they trade off differently. One: single-deal SPVs. Maximum control, deal-by-deal terms. The cost is administrative sprawl — dozens of entities, each with filings and tax returns.',
        pauseAfter: 650,
        scene: P('threeWays', 'c5-ways', {
          focus: 1,
        }),
      },
      {
        vo:
          'Two: club deals. Two or three families form one vehicle together and split the diligence. You access bigger deals — but you inherit partner risk. Different time horizons, different risk appetites, different exit needs. The families that do this well agree in writing, before wiring money, on capital calls, follow-ons, and exit triggers. The ones that don\u2019t discover their differences at the worst possible moment.',
        pauseAfter: 750,
        scene: P('threeWays', 'c5-ways', {
          focus: 2,
        }),
      },
      {
        vo:
          'Three: sidecars. Pre-committed capital alongside a manager, deployed across multiple deals, often at discounted fees — think 0.5–1% management and 10–15% carry instead of the standard. Efficient, repeatable — but you\u2019re taking allocation risk on the manager\u2019s future deal flow.',
        pauseAfter: 750,
        scene: P('threeWays', 'c5-ways', {
          focus: 3,
        }),
      },
      {
        vo:
          'Now the other side of the ledger — the part the co-investing brochures underweight.',
        pauseAfter: 500,
        voStyle: 'calm',
        scene: P('host', 'c5-flip', {
          stage: 'spot',
          gesture: 'openPalm',
          expression: 'serious',
          kicker: 'THE PRIVATE LEDGER · CH 05',
          headline: 'The other side of\nthe ledger.',
          sub: 'The part the co-investing brochures underweight.',
        }),
      },
      {
        vo:
          'First: concentration. A fund position fails at the margin. A co-investment fails at the center. Zero fees on a zero is still zero.',
        pauseAfter: 700,
        dropOut: true,
        scene: P('trapdoorList', 'c5-traps', {
          focus: 1,
        }),
      },
      {
        vo:
          'Second: adverse selection. Ask why you\u2019re being shown the deal. Sometimes the answer is genuine relationship access. Sometimes the sponsor needs to fill an equity gap the fund can\u2019t or won\u2019t take. You will not always be told which.',
        pauseAfter: 700,
        scene: P('trapdoorList', 'c5-traps', {
          focus: 2,
        }),
      },
      {
        vo:
          'Third: compressed diligence. Fund investing gives you months to evaluate a manager. Co-investments often give you weeks to evaluate a company — a fundamentally different skill. And fourth: follow-on obligations. Deals need rescue capital. If you can\u2019t write the second check, your first check can get diluted — or worse.',
        pauseAfter: 750,
        scene: P('trapdoorList', 'c5-traps', {
          focus: 3,
        }),
      },
      {
        vo:
          'So here\u2019s the line I\u2019d underline in this entire video: co-investing is a capacity decision before it is an investment decision. If your structure — your VFO, your club, your lean office — can\u2019t do company-level diligence and hold reserves for follow-ons, the fee savings are not free. You\u2019re being paid to absorb risk someone else declined.',
        pauseAfter: 850,
        voStyle: 'reveal',
        dropOut: true,
        scene: P('bigText', 'c5-line', {
          lines: ['A CAPACITY DECISION', 'BEFORE AN INVESTMENT DECISION.'],
        }),
      },
      {
        vo:
          'And that brings us to the market context — because the last three years changed what \u201cprivate markets\u201d even means for returns.',
        pauseAfter: 600,
        scene: P('host', 'c5-bridge', {
          stage: 'chartstand',
          gesture: 'leanIn',
          expression: 'curious',
          kicker: 'THE PRIVATE LEDGER · CH 06',
          headline: 'The market context\nchanged.',
          sub: 'The last three years rewrote private markets.',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 6 — THE PRIVATE MARKETS REALITY CHECK (15:30–18:00)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch6',
    title: 'The private markets reality check',
    beats: [
      {
        vo:
          'Remember the opening number: private markets are 29% of the average North American family office portfolio, per RBC and Campden. The largest single asset class in the survey. So the honest question is: has it been earning its place?',
        pauseAfter: 700,
        scene: P('host', 'c6-lead', {
          stage: 'chartstand',
          gesture: 'present',
          expression: 'serious',
          kicker: 'THE PRIVATE LEDGER · CH 06',
          headline: 'Remember the opening\nnumber: 29%.',
          sub: 'Private markets in the average family office portfolio.',
        }),
      },
      {
        vo:
          'McKinsey\u2019s 2026 Global Private Markets Report gives the uncomfortable answer. In 2025, top-quartile global buyout funds — the best twenty-five percent — returned a pooled IRR of about 8%. The S&P 500 returned 18%. MSCI World, 22%.',
        pauseAfter: 800,
        dropOut: true,
        scene: P('barsCompare', 'c6-returns', {
          title: '2025 returns',
          source: 'McKinsey GPMR 2026',
          bars: [
            { label: 'top-quartile buyout funds', value: 8, tag: 'the BEST 25%', tone: 'down' },
            { label: 'S&P 500', value: 18, tone: 'up' },
            { label: 'MSCI World', value: 22, tone: 'up' },
          ],
          footnote: 'top quartile = the best 25% of funds',
        }),
      },
      {
        vo:
          'Let that sit. The best quartile of an entire asset class delivered less than half of what a public index fund delivered — an index fund anyone can buy for three basis points. And the older vintages are worse: McKinsey puts 2015–17 buyout vintages at roughly 2% IRR.',
        pauseAfter: 800,
        voStyle: 'reveal',
        scene: P('vintageChart', 'c6-vintages', {
          title: 'Buyout vintage IRR',
          source: 'McKinsey GPMR 2026',
          bars: [
            { label: '2015–17 vintages', value: 2, tone: 'down' },
            { label: 'newer vintages', value: 15, tag: 'largely unrealized marks', tone: 'gold' },
          ],
          footnote: 'paper returns are not distributions',
        }),
      },
      {
        vo:
          'The liquidity picture compounds it. More than 16,000 portfolio companies — 52% of all buyout-backed inventory — have now been held over four years, the highest share on record. The typical hold is now more than six and a half years. McKinsey\u2019s phrase for investor liquidity is \u201cmore a trickle than a flood.\u201d Your capital isn\u2019t just earning less. It\u2019s staying locked longer.',
        pauseAfter: 800,
        scene: P('lockupVisual', 'c6-lockup', {
          title: 'THE LOCK-UP',
          stat: { big: '52%', label: 'of buyout-backed companies held >4 years', tone: 'down' },
          stat2: { big: '6.5+ yrs', label: 'the typical hold — highest on record', tone: 'gold' },
          companies: 16000,
          quote: '\u201cmore a trickle than a flood\u201d — McKinsey, on liquidity',
        }),
      },
      {
        vo:
          'Now — the other side, because the data has one.',
        pauseAfter: 450,
        scene: P('host', 'c6-otherside', {
          stage: 'spot',
          gesture: 'openPalm',
          expression: 'warm',
          kicker: 'THE PRIVATE LEDGER · CH 06',
          headline: 'Now — the other side.',
          sub: 'Because the data has one.',
        }),
      },
      {
        vo:
          '2025 was also a genuine recovery year for the industry: deals above 500 million dollars rose 44% to over a trillion dollars, the highest on record for that size bracket. Exit value rose over 40%. IPO exit volume nearly doubled. The machinery is moving again. And the strategic logic of privates was never \u201cbeat the S&P every year\u201d — it\u2019s access to companies and return streams public markets don\u2019t offer, over horizons public investors won\u2019t hold. Newer vintages show around 15% IRR — though McKinsey is careful to note those are largely unrealized marks. Paper returns are not distributions.',
        pauseAfter: 850,
        scene: P('recoveryStats', 'c6-recovery', {
          title: '2025 — the recovery year',
          source: 'McKinsey GPMR 2026',
          stats: [
            { big: '+44%', label: 'deals >$500M — to over $1T', tone: 'up' },
            { big: '+40%', label: 'exit value', tone: 'up' },
            { big: '~2\u00d7', label: 'IPO exit volume', tone: 'up' },
          ],
          kicker: 'paper returns are not distributions',
        }),
      },
      {
        vo:
          'And the families themselves are adjusting. Citi\u2019s 2026 survey of 350-plus family offices found nearly half increased public equity exposure during the year — public markets became the top destination for new capital, precisely because of the liquidity and transparency this chapter just described.',
        pauseAfter: 700,
        scene: P('statCards', 'c6-citi', {
          title: 'The families are adjusting',
          source: 'Citi · 2026 Global Family Office Report · 350+ offices',
          cards: [
            { big: '~\u00bd', label: 'increased public equity exposure', tone: 'up' },
            { big: '#1', label: 'public markets — top destination for new capital', tone: 'gold' },
          ],
        }),
      },
      {
        vo:
          'So the balanced read is this: private markets remain a legitimate pillar — but the era of treating a fund commitment as automatically sophisticated is over. The families getting this right are doing fewer, more selective deals, demanding deal-level transparency, and keeping more liquidity than the 2021 playbook prescribed. Which is exactly why the last chapter — the least glamorous one — is the one that actually decides whether any of this survives.',
        pauseAfter: 850,
        scene: P('balancedScale', 'c6-balance', {
          leftTitle: 'THE CASE FOR PRIVATES',
          leftItems: ['access', 'control', 'horizon'],
          rightTitle: 'THE CASE FOR CAUTION',
          rightItems: ['8% vs 18%', 'record lock-ups', 'unrealized marks'],
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CHAPTER 7 — GOVERNANCE: WHY THE $20 BILLION DIED (18:00–20:30)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'ch7',
    title: 'Governance: why the $20 billion died',
    beats: [
      {
        vo:
          'Let\u2019s close the loop from the cold open. Archegos wasn\u2019t only a leverage story. It was a governance story. One principal. No independent risk authority with the power to say no. No investment committee that could force deleveraging. Total control — right up until total control meant total loss. Bill Hwang was convicted of fraud and market manipulation and sentenced to eighteen years in prison in November 2024.',
        pauseAfter: 850,
        voStyle: 'urgent',
        scene: P('governancePostmortem', 'c7-postmortem', {
          title: 'THE GOVERNANCE POST-MORTEM',
          failures: [
            { n: '1', text: 'one principal — total control' },
            { n: '2', text: 'no independent risk authority' },
            { n: '3', text: 'no committee that could force deleveraging' },
          ],
          verdict: 'Bill Hwang · convicted · 18 years · November 2024',
          kicker: 'the structure did exactly what it was designed to do',
        }),
      },
      {
        vo:
          'The family office structure did exactly what it was designed to do: it gave one person absolute authority. Nothing in the structure required that authority to be checked.',
        pauseAfter: 800,
        dropOut: true,
        scene: P('bigText', 'c7-absolute', {
          lines: ['ABSOLUTE AUTHORITY.', 'ZERO CHECKS.'],
        }),
      },
      {
        vo:
          'That\u2019s the extreme case. The everyday case is quieter, and the survey data shows it everywhere. Citi\u2019s 2026 report: about one-third of family offices expect a leadership transition within five years — yet respondents cite unclear succession plans and unprepared next-generation leaders as significant challenges. And the 2026 RBC/Campden North America report found that roughly half of family offices lack a complete succession plan. Half. These are the most sophisticated private investors in the world, and a coin flip\u2019s worth of them haven\u2019t documented who takes over.',
        pauseAfter: 900,
        scene: P('successionGap', 'c7-succession', {
          title: 'The succession gap',
          stats: [
            { big: '1/3', label: 'expect a leadership transition within 5 years', tone: 'gold' },
            { big: '~\u00bd', label: 'lack a complete succession plan', tone: 'down' },
          ],
          source: 'Citi 2026 · RBC / Campden 2026',
          kicker: 'a coin flip\u2019s worth haven\u2019t documented who takes over',
        }),
      },
      {
        vo:
          'Now, about that famous statistic. You\u2019ve heard it: \u201c70% of family wealth is gone by the second generation, 90% by the third.\u201d It traces back to a study by the Williams Group of a few thousand families, and it has been repeated for twenty years. But it deserves real skepticism: the underlying methodology has never been fully published for independent review, \u201cfailure\u201d mixes investment losses with family conflict and simple asset dilution across more descendants, and wealth that splits across twelve heirs looks like \u201closs\u201d even when every heir is rich.',
        pauseAfter: 900,
        scene: P('mythStrike', 'c7-myth', {
          myth: '70% gone by gen 2 · 90% by gen 3',
          origin: 'the Williams Group study · repeated for 20 years',
          strikes: [
            'methodology never fully published for independent review',
            '\u201cfailure\u201d mixes losses, conflict, and dilution',
            'twelve rich heirs reads as \u201closs\u201d',
          ],
          verdict: 'not an audited fact — treat it with suspicion',
        }),
      },
      {
        vo:
          'I\u2019m not telling you the number is wrong — I\u2019m telling you it\u2019s not the audited fact it\u2019s usually presented as, and you should be suspicious of any advisor who leads with it.',
        pauseAfter: 700,
        voStyle: 'calm',
        scene: P('host', 'c7-mythhost', {
          stage: 'spot',
          gesture: 'shrug',
          expression: 'skeptical',
          kicker: 'THE PRIVATE LEDGER · CH 07',
          headline: 'Not wrong —\nbut not audited.',
          sub: 'The industry\u2019s most-quoted statistic, examined.',
        }),
      },
      {
        vo:
          'What is well-documented is narrower and more useful: the surveys above show succession planning is the most common institutional gap, and practitioners consistently identify family conflict and unprepared heirs — not market returns — as the dominant cause of wealth erosion. The portfolio rarely kills the family. The decision process does.',
        pauseAfter: 800,
        voStyle: 'reveal',
        scene: P('bigText', 'c7-decision', {
          lines: ['THE PORTFOLIO RARELY KILLS', 'THE FAMILY. THE DECISIONS DO.'],
        }),
      },
      {
        vo:
          'So what does good governance actually look like? The research converges on three pillars — and they scale down. You can run all three at twenty million:',
        pauseAfter: 600,
        scene: P('host', 'c7-pillars-lead', {
          stage: 'chartstand',
          gesture: 'present',
          expression: 'warm',
          kicker: 'THE PRIVATE LEDGER · CH 07',
          headline: 'Three pillars of\ngood governance.',
          sub: 'They scale down to $5M.',
        }),
      },
      {
        vo:
          'People: an investment committee. Even if it\u2019s you, your spouse, and one independent advisor. Its job is to make investment decisions as a body, not as an individual mood.',
        pauseAfter: 650,
        scene: P('pillarTrio', 'c7-pillars', {
          focus: 1,
        }),
      },
      {
        vo:
          'Authority: a written charter. One page is enough to start. What can the committee approve alone? What needs family consent? What\u2019s off-limits — leverage limits, concentration caps, sectors you won\u2019t touch? Archegos, formally, had no document that could stop Bill Hwang. Your charter is the document that can stop you.',
        pauseAfter: 750,
        scene: P('pillarTrio', 'c7-pillars', {
          focus: 2,
        }),
      },
      {
        vo:
          'Process: a fixed cadence. Quarterly meetings, written minutes, every decision documented with its rationale. This feels bureaucratic until the day two family members remember the same decision differently — and the minutes settle it in thirty seconds.',
        pauseAfter: 750,
        scene: P('pillarTrio', 'c7-pillars', {
          focus: 3,
        }),
      },
      {
        vo:
          'That\u2019s it. Not a forty-page family constitution. One page of decision rights, one recurring meeting, one written record. The billion-dollar version of governance is just this, with more lawyers.',
        pauseAfter: 800,
        voStyle: 'calm',
        scene: P('governanceCard', 'c7-govcard', {
          title: 'THAT\u2019S IT.',
          items: [
            'one page of decision rights',
            'one recurring meeting',
            'one written record',
          ],
          kicker: 'the billion-dollar version is just this, with more lawyers',
        }),
      },
    ],
  },

  // ─────────────────────────────────────────────────────────────────────────────
  // CLOSE — WHAT "ENOUGH" ACTUALLY MEANS (20:30–22:00)
  // ─────────────────────────────────────────────────────────────────────────────
  {
    id: 'close',
    title: 'What \u201cenough\u201d actually means',
    beats: [
      {
        vo:
          'So let\u2019s answer the title question. What is \u201cenough\u201d for a family office?',
        pauseAfter: 550,
        scene: P('host', 'close-lead', {
          stage: 'spot',
          gesture: 'present',
          expression: 'warm',
          kicker: 'THE PRIVATE LEDGER · CLOSE',
          headline: 'So — what is\n‘enough’?',
          sub: 'Answering the title question.',
        }),
      },
      {
        vo:
          'The honest answer from the data: a fully-staffed single-family office starts making arithmetic sense around a hundred million, becomes clearly efficient somewhere between one-fifty and two-fifty, and is close to unquestionable above that. Below a hundred million, you\u2019re not buying capability — you\u2019re paying a premium for the word \u201coffice.\u201d',
        pauseAfter: 800,
        scene: P('enoughAnswer', 'close-answer', {
          rows: [
            { range: '~$100M', verdict: 'arithmetic starts to work', tone: 'muted' },
            { range: '$150–250M', verdict: 'clearly efficient', tone: 'up' },
            { range: '$250M+', verdict: 'close to unquestionable', tone: 'gold' },
            { range: 'below $100M', verdict: 'a premium for the word \u201coffice\u201d', tone: 'down' },
          ],
          source: 'J.P. Morgan · Campden / RBC · practitioner consensus',
        }),
      },
      {
        vo:
          'But here\u2019s the reframe I want to leave you with. \u201cEnough\u201d was never really a net-worth number. It\u2019s the point where your complexity — entities, jurisdictions, generations, illiquid deals — outgrows your current coordination. A twenty-million-dollar family with three trusts and a co-investment program may need more governance than a hundred-million-dollar family in index funds.',
        pauseAfter: 850,
        voStyle: 'reveal',
        scene: P('complexityReframe', 'close-reframe', {
          big: 'COMPLEXITY',
          sub: 'entities · jurisdictions · generations · illiquid deals',
          vs: 'net worth',
          example: '$20M + three trusts + a co-invest program > $100M in index funds',
        }),
      },
      {
        vo:
          'So the playbook, compressed: below fifteen million, coordinate your advisors yourself and pay for consolidation. Fifteen to fifty, hire the quarterback — the virtual family office. Fifty to a hundred, run the lean office and price it honestly against a multi-family office. Above a hundred, have the real single-family conversation. And at every single tier: charter, committee, cadence — because the structure preserves the wealth, but the governance is what preserves the family.',
        pauseAfter: 900,
        scene: P('playbookLadder', 'close-playbook', {
          focus: 0,
          hold: true,
        }),
      },
      {
        vo:
          'Bessemer figured this out in 1974. Archegos proved the inverse in 2021. The data in between is just the arithmetic.',
        pauseAfter: 750,
        voStyle: 'reveal',
        dropOut: true,
        scene: P('bookendLine', 'close-bookend', {
          left: { year: '1974', text: 'Bessemer shares the infrastructure', tone: 'up' },
          right: { year: '2021', text: 'Archegos proves the inverse', tone: 'down' },
        }),
      },
      {
        vo:
          'If you\u2019re operating in one of these tiers right now, I want to hear which one — and which structure you actually chose — in the comments; the real-world answers are more valuable than any report I can cite. If this saved you from a six-figure mistake, share it with the one person you know who\u2019s about to make it. And the next video breaks down the co-investment diligence checklist — the exact questions to ask before wiring into a deal. Subscribe so it finds you.',
        pauseAfter: 800,
        scene: P('commentPrompt', 'close-comment', {
          question: 'Which tier are you operating in — and what did you choose?',
          sub: 'the real-world answers are more valuable than any report I can cite',
        }),
      },
      {
        vo: 'I\u2019ll see you in the next one.',
        pauseAfter: 600,
        voStyle: 'calm',
        scene: P('endScreen', 'close-end', {}),
      },
    ],
  },
];

// ── Upload kit metadata (from the script's production notes) ─────────────────
export const TITLE_OPTIONS = [
  'The Family Office Playbook: What $5M–$50M Should Actually Build',
  'Why a Family Office Is a Bad Idea Until $100M (And What to Do Instead)',
  'Family Offices: The $900,000 Mistake Wealthy Families Keep Making',
];

export const DESCRIPTION_BODY =
  'A single-family office costs ~$900K/year before investment fees (J.P. Morgan, 2026). Here\u2019s the real break-even math, the structures that work from $5M to $50M, how co-investing actually functions — and why governance, not returns, decides whether wealth survives.\n\nSources: RBC/Campden Wealth North America Family Office Report 2025 & 2026; J.P. Morgan Global Family Office Report 2026; McKinsey Global Private Markets Report 2026; Citi Global Family Office Report 2025/2026; SEC Rule 202(a)(11)(G)-1; U.S. DOJ (Archegos).';

export const DESCRIPTION_TAIL =
  'This video is for informational purposes only and does not constitute investment, legal, or tax advice. Figures are survey averages and practitioner estimates; individual circumstances vary. Consult qualified professionals before acting.\n\nSubscribe for institutional-grade breakdowns of private wealth structures \u2192\n\n#FamilyOffice #PrivateEquity #WealthManagement';

export const KEY_SOURCES_LINE =
  'J.P. Morgan Global Family Office Report 2026 · RBC & Campden Wealth NA Family Office Report 2025/2026 · McKinsey Global Private Markets Report 2026 · Citi Global Family Office Report 2025/2026 · SEC Rule 202(a)(11)(G)-1 · U.S. DOJ (Archegos) · Bessemer Trust';

export const TAGS = [
  'family office', 'single family office', 'multi family office', 'virtual family office',
  'co-investing', 'private equity', 'private markets', 'wealth management',
  'HNW wealth', 'succession planning', 'family governance', 'SPV',
  'Archegos', 'Bessemer Trust', 'portfolio management',
];

export const PINNED_COMMENT =
  'Which tier are you operating in right now — the coordinated network, the VFO, the lean office, or the real SFO conversation — and what did you actually choose? The real-world answers here are more valuable than any report I can cite.\n\nFull sources appendix is in the description. This video is informational, not advice.';

export const NEXT_VIDEO_DEFAULT =
  'The Co-Investment Diligence Checklist — Every Question to Ask Before Wiring Into a Deal';

export const VIDEO_TITLE =
  'The Family Office Playbook: What $5M–$50M Should Actually Build';

export function totalBeats(): number {
  return SCRIPT.reduce((n, c) => n + c.beats.length, 0);
}

/**
 * U-05 (report Upgrade 5 — THE FIRST-UPLOAD CUT): a 12-15 minute edit of
 * the full film for a NEW channel's first uploads — cold open (trimmed to
 * the two numbers + the promise), the cost math (the JPM table + curve),
 * the virtual-family-office ladder (the framework to save), the governance
 * myth-strike, and the close + playbook. Same 1080p30 render, same scenes;
 * only the chapter selection changes (retention research: a 26-min first
 * upload on a cold channel wastes its watch-time signal).
 */
export const FIRST_UPLOAD_CUT: ChapterSpec[] = [
  SCRIPT[0], // the cold open — the two numbers
  SCRIPT[2], // ch2: the cost math nobody shows you
  SCRIPT[4], // ch4: the virtual family office + the decision ladder
  SCRIPT[7], // ch7: governance — the myth-strike beat
  SCRIPT[8], // the close + the playbook
];
