/* Evidence-backed, read-only queries for the Makkal Kanakku Tamil Nadu release. */
(function (root) {
  'use strict';

  const financeAliases = {
    revenueReceipts: ['state revenue', 'revenue receipts', 'recurring revenue', 'revenue did tamil nadu receive'],
    ownTax: ['own tax', 'state tax revenue'], nonTax: ['non tax revenue'],
    unionTaxes: ['tax devolution', 'union tax', 'central tax share', 'share of central taxes'],
    grants: ['grant', 'grants', 'grants in aid', 'union grants', 'central grants'],
    capitalReceipts: ['capital receipts'], loanRecoveries: ['loan recoveries'],
    otherCapitalReceipts: ['other capital receipts'], financing: ['borrowing', 'financing'],
    totalReceipts: ['total receipts', 'total money received', 'total income'],
    revenueExpenditure: ['revenue expenditure', 'revenue spending'],
    capitalExpenditure: ['capital expenditure', 'capital spend', 'capital spending', 'capex'],
    totalExpenditure: ['state expenditure', 'total spending', 'total expenditure', 'spending', 'expenditure'],
    loansDisbursed: ['loans disbursed', 'advances disbursed'],
    interest: ['interest payments', 'interest paid'], pensions: ['pensions', 'pension'],
    salaries: ['salaries', 'salary', 'wages', 'payroll'], subsidies: ['subsidy', 'subsidies'],
    revenueBalance: ['revenue deficit', 'revenue surplus'], fiscalBalance: ['fiscal deficit', 'fiscal balance'],
    primaryBalance: ['primary deficit', 'primary balance'],
    sgst: ['sgst', 'state gst'], stamps: ['stamp duty', 'registration'],
    land: ['land revenue'], sales: ['sales tax', 'trade tax'], excise: ['excise'],
    otherTaxes: ['other taxes', 'other duties'],
    generalSpending: ['general sector spending', 'general services'],
    socialSpending: ['social sector spending', 'social services spending'],
    economicSpending: ['economic sector spending', 'economic services spending'],
    grantSpending: ['grants paid', 'grants and contributions paid', 'grants expenditure'],
  };
  const schemeAliases = {
    'magalir-2500': ['2500 pledge', '2500', '2500 guarantee', 'higher magalir benefit', 'magalir thittam'],
    'magalir-1000': ['magalir urimai', 'women cash transfer', '1000 transfer', 'magalir 1000'],
    'domestic-power': ['free electricity', '200 free units', 'free power'],
    'universal-pds': ['universal pds', 'special pds', 'free rice'],
    'kamarajar-breakfast': ['breakfast', 'school breakfast'],
    'vettri-payanam': ['free bus', 'free bus travel', 'vetri payanam'],
    'gold-ring': ['gold ring', 'gold rings', 'thaai maaman', 'thaimaaman'],
    'annapoorani-lpg': ['lpg support', 'lpg subsidy', 'annapoorani', 'cooking gas'],
    'vetri-magalir': ['goat rearing', 'vetri magalir', 'free goats', 'goats'],
    'pds-wheat-pilot': ['wheat flour', 'packaged wheat', 'pds wheat'],
    'vetri-laptops': ['laptop', 'laptops', 'free laptop', 'free laptops'],
    'annan-seer': ['marriage assistance', 'bridal assistance', 'annan seer'],
  };
  const workAliases = {
    'basin-bridge-dpr': ['basin bridge', 'basin bridge dpr'],
    'kakkivadanpatti-drain': ['kakkivadanpatti', 'west street drainage', 'vembakottai drainage'],
    'jjm-fund-handoff': ['jal jeevan mission', 'jjm', 'rural water fund'],
    'housing-unspent': ['housing funding carried forward', 'unspent rural housing', 'unspent housing'],
    'chennai-autism-centre': ['autism centre', 'autism center'],
  };
  const sectorAliases = {
    housing: ['pm janman', 'pmay g', 'houses', 'housing'],
    'public-finance': ['state accounts'],
    water: ['water', 'tap water', 'drinking water'],
    jobs: ['jobs', 'unemployment', 'labour', 'labor'],
    health: ['health', 'maternal mortality'],
    education: ['school education', 'dropout'],
    agriculture: ['agriculture', 'farming'],
    energy: ['electricity', 'renewables'],
    transport: ['transport', 'roads', 'road safety'],
    'rural-employment': ['mgnrega', 'rural jobs', 'person days'],
    pds: ['pds', 'ration'],
  };
  const schemeOffices = {
    'magalir-1000': 'Social Security Scheme Directorate',
  };
  const districtAliases = {
    nilgiris: ['the nilgiris', 'nilgiris district'],
    tiruvallur: ['thiruvallur', 'tiruvallur district'],
    tiruchirappalli: ['trichy', 'tiruchi', 'tiruchirapalli'],
    kanniyakumari: ['kanyakumari', 'kanniyakumari district'],
    thiruvarur: ['tiruvarur', 'thiruvarur district'],
    thoothukudi: ['tuticorin', 'thuthukudi'],
    tirunelveli: ['nellai', 'tirunelveli district'],
    viluppuram: ['villupuram', 'viluppuram district'],
    sivaganga: ['sivagangai', 'sivaganga district'],
    tenkasi: ['thenkasi', 'tenkasi district'],
    ranipet: ['ranippettai', 'ranipettai'],
    kallakurichi: ['kallakkurichi', 'kallakurichi district'],
  };
  const monthNames = ['January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'];
  const amounts = new Intl.NumberFormat('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const duration = new Intl.NumberFormat('en-IN', {maximumFractionDigits: 2});
  const clock = new Intl.DateTimeFormat('en-IN', {dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata'});
  const normal = (value) => typeof value === 'string' ? value.normalize('NFKC').toLowerCase()
    .replace(/(\d),(?=\d)/g, '$1')
    // Collapse dotted initials (N.H.M. -> nhm) so they can match initials
    // aliases. Only a run of single letters each followed by a dot qualifies,
    // so ordinary sentences with full stops are normalised exactly as before.
    .replace(/(?:\b\p{L}\.){2,}/gu, (run) => run.replace(/\./g, ''))
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim() : '';
  const has = (text, phrase) => Boolean(phrase) && (' ' + text + ' ').includes(' ' + phrase + ' ');
  const rows = (value, key) => Array.isArray(value) ? value :
    [value?.[key], value?.rows, value?.records].find(Array.isArray) ?? [];
  const quote = (value) => typeof value === 'string' && value.trim() ? value.trim() : null;
  const isNumber = (value) => typeof value === 'number' && Number.isFinite(value);
  const byId = (records, id) => records.find((record) => record.id === id);
  const join = (parts) => parts.filter(Boolean).join(' ');
  const uniq = (values) => [...new Set(values.filter(Boolean))];
  const districtKey = (value) => {
    const words = normal(value).replace(/^the /, '').replace(/ district$/, '');
    return Object.entries(districtAliases).find(([, aliases]) => aliases.includes(words))?.[0] ?? words;
  };

  function sources(value) {
    const result = [];
    const keys = new Set();
    for (const entry of Array.isArray(value) ? value : [value]) {
      try {
        const url = new URL(entry?.url);
        if (url.protocol !== 'https:' || url.username || url.password || !entry.title || !entry.locator) continue;
        const key = url.href + ' ' + entry.locator;
        if (keys.has(key)) continue;
        keys.add(key);
        result.push({title: entry.title, url: url.href, locator: entry.locator});
      } catch {
        // Invalid or absent source entries cannot support claims.
      }
    }
    return result;
  }

  function evidence(label, value, period, office, records, extra = {}) {
    return {label, value, period: period ?? null, office: office ?? null, sources: sources(records), ...extra};
  }

  function response(status, topic, summary, facts = [], nextAction = null, gaps = []) {
    return {status, topic, summary, facts, nextAction, gaps: uniq(gaps)};
  }

  function matchRecords(text, records, aliases, fields) {
    const ranked = records.map((record) => {
      const names = uniq([...fields.map((field) => normal(record[field])),
        ...(aliases[record.id] ?? []).map(normal)]);
      const matches = names.filter((name) => has(text, name));
      return {record, score: Math.max(0, ...matches.map((name) => name.length))};
    }).filter((entry) => entry.score).sort((a, b) => b.score - a.score);
    return ranked.filter((entry, index) => !index || entry.score === ranked[0].score).map(({record}) => record);
  }

  function releaseRecords(db) {
    const community = rows(db.community, 'cases').filter((record) => record.status === 'verified');
    const superseded = new Set(community.map((record) => record.supersedes).filter(Boolean));
    const works = [...rows(db.works, 'works'), ...rows(db.welfareLocal, 'cases'), ...community]
      .filter((record, index, list) => !superseded.has(record.id) &&
        list.findIndex((item) => item.id === record.id) === index);
    return {works, schemes: rows(db.schemes, 'schemes'), sectors: rows(db.sectors, 'sectors')};
  }

  function districtNames(db, records) {
    return uniq([...rows(db.districts, 'districts').map((entry) => entry.district ?? entry.name),
      ...records.works.map((entry) => entry.district).filter((name) => normal(name) !== 'statewide'),
      ...records.sectors.flatMap((entry) => rows(entry.districtRows).map((item) => item.district))]);
  }

  function inferDistrict(text, districtList) {
    const matches = districtList.filter((name) => [normal(name), districtKey(name),
      ...(districtAliases[districtKey(name)] ?? [])].some((alias) => has(text, alias)));
    return matches.sort((a, b) => b.length - a.length)[0] ?? null;
  }

  function uncertainty(topic, description, next, records = []) {
    return response('no-evidence', topic, description, records, next);
  }

  function contextualGap(text) {
    return /\b(delay|late|overdue|failed|failure|missing|gaps?|unspent|why|pending|happened|status)\b/.test(text);
  }

  function datesAllowed(text, period) {
    const requested = [...text.matchAll(/\b20\d{2}\b/g)].map(([year]) => year);
    const documented = [...normal(period).matchAll(/\b20\d{2}\b/g)].map(([year]) => year);
    return !requested.length || requested.every((year) => documented.includes(year));
  }

  function datedOfficeRecord(text, asOf) {
    if (!asOf || !datesAllowed(text, asOf)) return false;
    const date = asOf.match(/^(20\d{2})-(\d{2})-(\d{2})$/);
    if (!date) return true;
    const exact = text.match(/\b(20\d{2}) (\d{2}) (\d{2})\b/);
    if (exact) return date[0] === exact.slice(1).join('-');
    const monthIndex = monthNames.findIndex((name) => {
      const token = normal(name);
      return [token, token.slice(0, 3)].some((alias) => has(text, alias + ' ' + date[1]) ||
        has(text, 'in ' + alias) || has(text, 'during ' + alias));
    });
    return monthIndex < 0 || Number(date[2]) === monthIndex + 1;
  }

  function caseAnswer(record, text, district) {
    const office = quote(record.responsibleOffice);
    const src = sources(record.sources);
    const followUp = office ? 'Ask ' + office + ' for the listed missing records and their document IDs.' :
      'Request the missing records and their document IDs from the implementing office.';
    if (district && districtKey(record.district) !== districtKey(district)) {
      return uncertainty('case', 'This release has no matching case for ' + district + '.',
        'Find the district work, transfer, or tender ID and the implementing office’s record.');
    }
    if (!datesAllowed(text, record.period)) {
      return uncertainty('case', 'The cited case covers ' + record.period + '.', followUp);
    }
    if (!src.length) return uncertainty('case', 'The case has no linked source to verify its details.', followUp);
    const facts = [evidence('Documented claim', record.claim, record.period, office, src, {recordId: record.id})];
    if (record.amount) facts.push(evidence('Amount or output reported', record.amount, record.period, office, src));
    if (record.district || record.locality) {
      facts.push(evidence('Location', [record.district, record.locality].filter(Boolean).join(' · '),
        record.period, office, src));
    }
    const wantsTiming = /\b(hours?|days?|when|timeline|duration|deadline|time|scheduled|opened|closed|hand off)\b/.test(text);
    const wantsLabor = /\b(staff|staffing|labour|labor|worked|timesheet|consultant hours|person hours|effort)\b/.test(text);
    const laborSource = src.find((entry) => entry.url === record.labor?.sourceUrl);
    const qualifiedLabor = laborSource && isNumber(record.labor.personHours) && record.labor.personHours >= 0 &&
      quote(record.labor.locator) && quote(record.labor.office);
    const gaps = [...rows(record.gaps)];
    if (contextualGap(text) && quote(record.failure)) {
      facts.push(evidence('Documented issue', record.failure, record.period, office, src));
    }
    if (wantsTiming || wantsLabor) {
      const events = rows(record.events);
      for (const event of events) {
        const eventSource = src.find((entry) => entry.url === event.sourceUrl);
        const time = event.at && Number.isFinite(Date.parse(event.at)) ? clock.format(new Date(event.at)) + ' IST' :
          event.dateLabel ?? 'Exact timestamp unavailable';
        const kind = normal(event.kind) === 'scheduled' ? 'Scheduled' :
          normal(event.kind) === 'observed' ? 'Observed' : quote(event.kind);
        facts.push(evidence(event.label, [kind, time].filter(Boolean).join(' · '), record.period, event.office ?? office,
          eventSource ? [eventSource] : src, {timestamp: event.at ?? null, eventKind: kind}));
      }
      if (record.interval) {
        const start = Date.parse(events[record.interval.from]?.at);
        const end = Date.parse(events[record.interval.to]?.at);
        if (Number.isFinite(start) && Number.isFinite(end) && end >= start) {
          const hours = (end - start) / 3600000;
          facts.push(evidence(record.interval.label, duration.format(hours) + ' calendar hours', record.period,
            office, src, {numericValue: hours, unit: 'calendar hours'}));
        }
      }
      if (!events.length) gaps.push('Event-level timestamps are missing.');
    }
    if (qualifiedLabor) {
      facts.push(evidence('Certified staff effort', duration.format(record.labor.personHours) + ' person-hours',
        record.period, record.labor.office, [{...laborSource, locator: record.labor.locator}],
        {numericValue: record.labor.personHours, unit: 'person-hours'}));
    } else if (wantsLabor || wantsTiming) {
      gaps.push('No public timesheet or certified person-hour total is linked to this case.');
    }
    const summary = join([wantsLabor && !qualifiedLabor ?
      'Staff hours are unavailable in the cited record for ' + record.title + '.' : record.claim,
      office ? 'The responsible office recorded here is ' + office + '.' : null,
      contextualGap(text) && quote(record.failure) ? record.failure : null]);
    return response(gaps.length ? 'limited' : 'supported', 'case', summary, facts, followUp, gaps);
  }

  function schemeAnswer(scheme, text, district, records) {
    const local = district ? records.works.filter((record) => record.schemeId === scheme.id &&
      districtKey(record.district) === districtKey(district)) : [];
    if (district && !local.length) return uncertainty('scheme',
      'The release has no linked ' + scheme.name + ' record for ' + district + '.',
      'Ask the district implementing office for a dated coverage or disbursement record for this scheme.');
    if (local.length) return caseAnswer(local[0], text, district);
    const src = sources(scheme.sources);
    if (!src.length || !datesAllowed(text, scheme.period)) {
      return uncertainty('scheme', 'The requested scheme period is not supported by the sources in this release.',
        'Check the operative order and a matching payment or distribution record for the period.');
    }
    const office = quote(scheme.responsibleOffice) ?? schemeOffices[scheme.id] ?? null;
    const stage = evidence('Documented stage', scheme.stage, scheme.period, office, src, {recordId: scheme.id});
    const facts = [stage, evidence('Documented programme detail', scheme.detail, scheme.period, office, src),
      evidence('Evidence for the stage', scheme.reason, scheme.period, office, src)];
    const nextAction = office ? office + ' · ' + scheme.next : scheme.next;
    return response(scheme.stage === 'Delivered' ? 'supported' : 'limited', 'scheme', join([
      scheme.name + ' is recorded as ' + scheme.stage.toLowerCase() + ' for ' + scheme.period + '.', scheme.detail,
      office ? 'Follow up with the ' + office + '.' : null,
    ]), facts, nextAction, scheme.stage === 'Delivered' ? [] : [scheme.next]);
  }

  function sectorAnswer(sector, text, district) {
    if (district) {
      const local = rows(sector.districtRows).find((entry) => districtKey(entry.district) === districtKey(district));
      const src = local ? sources({title: 'Official district breakdown', url: local.sourceUrl, locator: local.locator}) : [];
      if (!local || !src.length || !datesAllowed(text, local.period)) {
        return uncertainty('sector', 'There is no matching ' + sector.name + ' observation for ' + district + '.',
          join(['Ask the relevant district office for disaggregated records.', sector.next]));
      }
      const office = quote(local.responsibleOffice) ?? (sector.id === 'housing' ?
        'Rural Development and Panchayat Raj Department' : sector.agency);
      return response('supported', 'sector', local.district + ' recorded ' + local.value + ' for ' +
        local.metric + ' as of ' + local.period + '.',
      [evidence(local.metric, local.value, local.period, office, src, {recordId: sector.id})],
      join(['Request a district update from ' + office + '.', sector.next]));
    }
    const src = sources(sector.sources);
    if (!src.length || !datesAllowed(text, sector.period)) {
      return uncertainty('sector', 'The requested observation period is unavailable for ' + sector.name + '.', sector.next);
    }
    const facts = [evidence(sector.metric, sector.value ?? 'Evidence gap', sector.period, sector.agency,
      src, {recordId: sector.id})];
    if (sector.target) facts.push(evidence('Target or comparator', sector.target, sector.period, sector.agency, src));
    const missing = sector.value == null;
    return response(missing ? 'limited' : 'supported', 'sector', join([
      missing ? 'A published observation for ' + sector.metric + ' is still missing in this release.' :
        sector.metric + ' was ' + sector.value + ' for ' + sector.period + '.', sector.interpretation,
    ]), facts, sector.next, missing ? [sector.next] : []);
  }

  function financeSource(finance, metric = {}) {
    const url = finance.source?.url;
    return sources({...finance.source,
      url: url && metric.page ? url.split('#')[0] + '#page=' + metric.page : url,
      locator: metric.locator ?? finance.source?.locator});
  }

  function money(value) {
    return isNumber(value) ? (value < 0 ? '−' : '') + '₹' + amounts.format(Math.abs(value)) + ' crore' :
      'Under compilation';
  }

  function financeMatches(text, metrics) {
    const selected = metrics.flatMap((metric) => {
      const candidates = uniq([normal(metric.label), ...(financeAliases[metric.id] ?? []).map(normal)]);
      return candidates.filter((candidate) => has(text, candidate)).map((phrase) => ({metric, phrase}));
    });
    const specific = selected.filter(({phrase}) => !selected.some((other) =>
      other.phrase.length > phrase.length && has(other.phrase, phrase)));
    const ids = uniq(specific.map(({metric}) => metric.id));
    return ids.slice(0, 6).map((id) => byId(metrics, id));
  }

  function monthRequest(text, finance, metric, prior) {
    const names = monthNames.map((name) => [normal(name), normal(name.slice(0, 3))]);
    const matches = names.flatMap((aliases, index) =>
      aliases.some((name) => has(text, name)) ? [index + 1] : []);
    if (matches.length !== 1) return null;
    const month = matches[0];
    const year = (prior ? finance.priorStart : finance.start)?.slice(0, 4);
    if (!year) return null;
    const field = prior ? 'prior' + metric.id[0].toUpperCase() + metric.id.slice(1) : metric.id;
    const monthly = rows(finance.months);
    const currentIndex = monthly.findIndex((item) => Number(item.month?.slice(5, 7)) === month);
    const current = monthly[currentIndex]?.[field];
    const previous = monthly[currentIndex - 1]?.[field];
    const cumulative = /\b(through|as of|to date|up to|upto|cumulative|ytd|ending)\b/.test(text);
    const period = (cumulative && month !== 4 ? 'April–' : '') + monthNames[month - 1] + ' ' + year;
    const needsDifference = !cumulative && month !== 4;
    const value = currentIndex < 0 || !isNumber(current) ? null :
      needsDifference ? (isNumber(previous) ? Math.round((current - previous) * 100) / 100 : null) : current;
    return {value, period, needsDifference, available: currentIndex >= 0};
  }

  function financeAnswer(finance, metrics, text, district, constituency, scheme = {}, db = {}) {
    const next = 'Check the Tamil Nadu Principal Accountant General’s next Accounts at a Glance and any revised figures.';
    if (district || constituency) return uncertainty('finance',
      'The cited accounts report statewide totals. This release has no matching substate financial breakdown for this account.',
      'Find a district or constituency work ID, departmental grant head, sanction, and treasury release to support a local total.');
    const schemeCorrection = scopeCorrection(db, 'finance', null, scheme, {
      notCoveredSummary: 'The finance figures in this release are state-level totals for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + (scheme.notCoveredScheme ?? '') + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide finance ' +
          'figures are shown for it here.',
      notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or check the ' +
          'state-level Finances for the statewide totals.',
    });
    if (schemeCorrection) return schemeCorrection;
    if (!finance?.period || !metrics.length) return uncertainty('finance',
      'Name a specific account such as grants, revenue receipts, salaries, or capital expenditure.', next);
    const requestedYears = [...text.matchAll(/\b20\d{2}\b/g)].map(([year]) => year);
    const current = finance.start?.slice(0, 4);
    const prior = finance.priorStart?.slice(0, 4);
    const annual = /\b(full year|fiscal year total|year end|annual actual|entire fiscal year|whole year)\b/.test(text);
    const estimate = /\b(budget(?:ed)?|allocation|estimate|provision)\b/.test(text);
    const unsupportedYears = requestedYears.some((year) => ![current, prior].includes(year));
    const administration = /\b(since|under|after)\b.{0,40}\b(vijay|may|inauguration|swearing)\b/.test(text);
    if (unsupportedYears || administration) {
      const explanation = administration ?
        'These accounts include time before and after the May change of government. The figures here do not isolate expenditure after the swearing-in.' :
        'This release covers ' + finance.period + ' and the matching prior-year period.';
      return uncertainty('finance', explanation, next);
    }
    const wantsPrior = requestedYears.includes(prior) && !requestedYears.includes(current) ||
      /\b(previous year|last year|prior year|a year earlier)\b/.test(text) && !/\b(compare|against|versus|vs|change)\b/.test(text);
    const comparable = /\b(compare|against|versus|vs|same period|year on year)\b/.test(text) ||
      requestedYears.includes(prior) && requestedYears.includes(current);
    const priorPeriod = (finance.period ?? '').replace(/20\d{2}$/, prior ?? 'prior year');
    const facts = [];
    const gaps = [];
    for (const metric of metrics) {
      const src = financeSource(finance, metric);
      if (!src.length) continue;
      const office = finance.source?.publisher;
      const monthly = monthRequest(text, finance, metric, wantsPrior);
      const monthPrior = monthly && comparable && !wantsPrior ? monthRequest(text, finance, metric, true) : null;
      const annualIsPrior = wantsPrior && estimate;
      const entries = monthly ? [{label: metric.label, value: monthly.value, period: monthly.period},
        ...(monthPrior ? [{label: metric.label + ' · prior actual', value: monthPrior.value, period: monthPrior.period}] : [])] :
        wantsPrior ? [{label: metric.label + ' · prior actual', value: annualIsPrior || annual ? null : metric.prior,
          period: annualIsPrior || annual ? 'FY ' + prior + '–' + current?.slice(-2) : priorPeriod}] :
        [{label: metric.label + ' · provisional actual', value: annual ? null : metric.actual,
          period: annual ? 'FY ' + finance.fy : finance.period},
        {label: metric.label + ' · prior actual', value: metric.prior, period: priorPeriod},
        {label: metric.label + ' · annual estimate', value: metric.budget, period: 'FY ' + finance.fy}];
      if (monthly && !monthly.available) gaps.push('The requested month ends outside the available fiscal series.');
      if (monthly?.needsDifference && monthly.available) gaps.push('Monthly amounts use the change between published cumulative figures and may differ by ₹0.01 crore due to rounding.');
      if (entries[0].value == null) gaps.push(annual || annualIsPrior ?
        'The annual actual or prior-year estimate requested is unavailable in this source.' :
        metric.label + ' has no reported actual for the requested period.');
      for (const entry of entries) {
        facts.push(evidence(entry.label, isNumber(entry.value) ? money(entry.value) : 'Unavailable',
          entry.period, office, src, {numericValue: entry.value ?? null, unit: finance.unit ?? '₹ crore',
          recordId: metric.id}));
      }
    }
    if (!facts.length) return uncertainty('finance', 'This account has no source in the release.', next);
    let summary;
    const metric = metrics[0];
    if (metrics.length === 1 && metric.id === 'grants' && !wantsPrior && !estimate &&
        !annual && !monthRequest(text, finance, metric, false) && isNumber(metric.actual) && isNumber(metric.prior)) {
      const difference = metric.actual - metric.prior;
      summary = 'Tamil Nadu recorded ' + money(metric.actual) + ' in grants and contributions in ' +
        finance.period + ', compared with ' + money(metric.prior) + ' in ' + priorPeriod + '.';
      if (difference) summary += ' The reported amount was ' + money(Math.abs(difference)) +
        (difference < 0 ? ' lower.' : ' higher.');
      gaps.push('The aggregate account does not give a scheme-by-scheme explanation for this change.');
    } else if (estimate && !wantsPrior && facts[2]?.numericValue != null) {
      summary = facts[2].label + ' was ' + facts[2].value + ' for ' + facts[2].period + '.';
    } else {
      const primary = facts[0];
      summary = primary.numericValue == null ? primary.label + ' is unavailable for ' + primary.period + '.' :
        primary.label + ' was ' + primary.value + ' for ' + primary.period + '.';
    }
    if (contextualGap(text) && metrics[0].id !== 'grants') {
      gaps.push('An aggregate account cannot establish the cause of a change or link its amount to beneficiary delivery.');
    }
    summary = scopePrefix(scheme, {coveredPrefix: 'The finance figures in this release are state-level totals for ' +
        'Tamil Nadu as a whole, not broken down by scheme — they are not ' + (scheme.coveredScheme ?? '') +
        ' figures. '}) + summary;
    return response(gaps.length || scheme.coveredScheme ? 'limited' : 'supported', 'finance', summary, facts, next, gaps);
  }

  function rosterRows(db, topic) {
    return topic === 'mla' ? rows(db.assembly, 'members') : rows(db.ministers, 'ministers');
  }

  function rosterScope(text, records, nameFields) {
    return records.map((record) => ({
      record,
      length: Math.max(0, ...nameFields.map((field) => normal(record[field]))
        .filter((name) => has(text, name)).map((name) => name.length)),
    })).filter((match) => match.length).sort((a, b) => b.length - a.length)[0]?.record;
  }

  function ministerScope(text, records) {
    if (/\b(chief minister|cm)\b/.test(text)) {
      if (has(text, 'deputy chief minister')) {
        return records.find((record) => normal(record.office).startsWith('deputy chief minister'));
      }
      return records.find((record) => normal(record.office).startsWith('chief minister'));
    }
    const exact = rosterScope(text, records, ['portfolio', 'office', 'name', 'id']);
    if (exact) return exact;
    const term = (text.match(/\bminister (?:for|of) (.+)$/)?.[1] ??
      text.match(/^(.*?)\bminister\b/)?.[1] ?? '').replace(/^(who (?:is|was) (?:the )?|name (?:the )?|current |the )+/, '')
      .replace(/ (?:in|of|for|on|as of) .+$/, '').trim();
    if (!term || ['tamil nadu', 'government', 'state', 'a', 'the'].includes(term)) return undefined;
    const matched = records.filter((record) => has(normal(record.office), term) || has(normal(record.portfolio), term));
    return matched.length === 1 ? matched[0] : undefined;
  }

  function availableName(name, standing) {
    return /\b(unverified|unknown|unavailable|pending|vacant|withheld|unconfirmed)\b/.test(normal(standing))
      ? null : quote(name);
  }

  function officeAnswer(db, role, text, district, constituency, record) {
    if (role === 'collector' || role === 'police') {
      if (!district) return response('clarify', 'office', 'Which district do you mean?',
        [], 'Enter a district name. Police commissionerates and district police are separately scoped offices.');
      const directory = rows(db.districts, 'districts').find((item) =>
        districtKey(item.name ?? item.district) === districtKey(district));
      const holder = directory?.[role];
      const office = quote(holder?.office) ??
        (role === 'collector' ? district + ' District Collectorate' : district + ' district police');
      const policeMismatch = role === 'police' && ((has(text, 'commissioner') && !has(normal(holder?.office), 'commissioner')) ||
        (has(text, 'superintendent of police') && !has(normal(holder?.office), 'superintendent')));
      if (policeMismatch) return uncertainty('office',
        'This release has no verified source for the requested police jurisdiction in ' + district + '.',
        'Check the police department directory for the named city commissionerate or district superintendent.');
      const linkedSources = sources(directory?.sources);
      const src = holder?.url ? linkedSources.filter((item) => item.url === holder.url) : [];
      if (holder?.url && !src.length) src.push(...sources({title: office + ' directory',
        url: holder.url, locator: holder.standing ?? 'Official district directory'}));
      const name = src.length && datedOfficeRecord(text, holder?.asOf) ?
        availableName(holder?.name, holder?.standing) : null;
      const nextAction = 'Check ' + office + ' in the dated official directory for the current appointment and jurisdiction.';
      const details = evidence(role === 'collector' ? 'District Collector' : 'Police leadership',
        name ?? 'No verified officeholder name in this release', holder?.asOf, office, src, {standing: holder?.standing ?? null});
      return response(name ? 'supported' : 'limited', 'office', name ?
        name + ' is listed for ' + office + ' in the record checked on ' + holder.asOf + '.' :
        'Use ' + office + ' for this office-level query. The requested officeholder’s name is not verified in this release.',
      [details], nextAction, name ? [] : ['A dated official officeholder record is required.']);
    }

    const records = rosterRows(db, role);
    const number = text.match(/\b(?:constituency|assembly seat)(?: (?:number|no))? (\d{1,3})\b/)?.[1];
    const key = role === 'mla' ? constituency ?? (number ? String(Number(number)) : null) : null;
    const selected = key ? records.find((item) =>
      [item.area, item.id, item.constituencyNo].some((alias) => normal(String(alias ?? '')) === normal(key))) :
      record ?? rosterScope(text, records, role === 'mla' ? ['area', 'name', 'id'] : ['portfolio', 'area', 'office', 'name', 'id']);
    if (!selected) {
      if (role === 'mla') {
        return response(key ? 'no-evidence' : 'clarify', 'office',
          key ? 'There is no verified assembly entry for ' + key + '.' :
            'Which Assembly constituency do you mean? A district can contain multiple constituencies.',
          [], 'Give the exact Assembly constituency name or number and check the dated Assembly directory.');
      }
      return response('clarify', 'office', 'Which ministerial portfolio or office do you mean?',
        [], 'Name the department or ministerial portfolio and check its official dated government allocation.');
    }
    const src = sources(selected.sources);
    const name = src.length && datedOfficeRecord(text, selected.asOf) ?
      availableName(selected.name, selected.standing) : null;
    const office = selected.office ?? (role === 'mla' ? 'Member of the Legislative Assembly' : 'Minister');
    const area = selected.portfolio ?? selected.area;
    const details = evidence(join([office, area ? '· ' + area : null]),
      name ?? 'No verified officeholder name in this release', selected.asOf, office, src,
      {standing: selected.standing ?? null, recordId: selected.id});
    const time = selected.asOf ? ' Evidence date: ' + selected.asOf + '.' : '';
    const current = /\b(current|now|today|sitting)\b/.test(text);
    const electionOnly = role === 'mla' && /\b(elected|election|winner|returned)\b/.test(normal(selected.standing));
    const gaps = [];
    if (!name) gaps.push('A dated official record for the requested officeholder or period is required.');
    if (electionOnly) gaps.push('Confirm current membership, vacancies, or later by-elections in Assembly records.');
    const distinction = role === 'mla' ? 'An MLA is an elected representative. The implementing department holds delivery and work records.' :
      'The portfolio identifies political responsibility. The department or implementing office holds operational records.';
    const namedRole = electionOnly ? ' is recorded as the election winner for ' : ' is listed for ';
    return response(gaps.length || !name || (current && electionOnly) ? 'limited' : 'supported', 'office',
      name ? join([name + namedRole + (area ?? office) + '.' + time, distinction]) :
        'The release has no dated, verified name for this role and period.',
      [details], role === 'mla' ? 'Check the Assembly’s dated membership record for this constituency.' :
        'Check the latest dated government portfolio allocation and the department’s official directory.', gaps);
  }

  function localAnswer(db, district, records) {
    const local = records.works.filter((record) => districtKey(record.district) === districtKey(district));
    const facts = local.filter((record) => sources(record.sources).length).map((record) => evidence(record.title,
      record.claim, record.period, record.responsibleOffice, record.sources, {recordId: record.id}));
    for (const sector of records.sectors) {
      const observation = rows(sector.districtRows).find((entry) => districtKey(entry.district) === districtKey(district));
      if (observation) facts.push(...sectorAnswer(sector, '', district).facts);
    }
    if (!facts.length) return uncertainty('district', 'This release has no linked district delivery observation for ' + district + '.',
      'Ask the district implementing office for a dated programme or work record.');
    return response('limited', 'district', 'These are the linked delivery records for ' + district + ' in this release.',
      facts, 'Choose a specific scheme, sector, or case to inspect its period, public records, and gaps.',
      ['The listed records cover specific observations and do not give a district-wide performance assessment.']);
  }

  const labelWords = {rule_not_kept_as_read: 'Rule not kept, as we read the audit report', inconsistency: 'Inconsistency',
    missing_evidence: 'Missing evidence', risk_signal: 'Risk signal'};

  function detFlags(db, surface) {
    return rows(db.detection?.flags).filter((flag) => (flag.surfaces ?? []).includes(surface));
  }

  function notCoveredSchemes(chain) {
    const raw = chain?.notCovered;
    if (Array.isArray(raw)) {
      return raw.map((entry) => typeof entry === 'string' ? entry : entry?.name).filter(Boolean);
    }
    if (typeof raw !== 'string' || !raw.trim()) return [];
    // Split the leading name list on commas and ' and ' that sit outside any
    // parenthetical, so a name carrying an acronym — e.g. 'Pradhan Mantri
    // Awaas Yojana-Gramin (PMAY-Gramin)' — is extracted whole, with the
    // parenthetical kept as an alias source for schemeNameAliases().
    const head = raw.split(/ have | has | are /)[0];
    const names = [];
    let depth = 0;
    let current = '';
    for (let i = 0; i < head.length; i++) {
      const ch = head[i];
      if (ch === '(') depth++;
      if (ch === ')') depth = Math.max(0, depth - 1);
      if (depth === 0 && ch === ',') { names.push(current); current = ''; continue; }
      if (depth === 0 && head.startsWith(' and ', i)) { names.push(current); current = ''; i += 4; continue; }
      current += ch;
    }
    names.push(current);
    return names.map((name) => name.trim().replace(/^the /i, '').trim()).filter(Boolean);
  }

  const genericFirstTokens = new Set(['national', 'central', 'state', 'tamil', 'india', 'indian',
    'rural', 'urban', 'public', 'general', 'prime', 'government']);

  // Generic scheme nouns that can never identify a scheme on their own.
  const genericSchemeNouns = new Set(['mission', 'yojana', 'abhiyan', 'scheme', 'programme', 'program']);

  // Common-English / generic-descriptor words that must never become
  // standalone scheme aliases, even when they appear inside a scheme name
  // (National Health Mission must not make bare 'health' a scheme name).
  const commonEnglishTokens = new Set(['health', 'education', 'water', 'school', 'housing',
    'house', 'houses', 'power', 'electricity', 'energy', 'transport', 'road', 'roads',
    'agriculture', 'farming', 'job', 'jobs', 'employment', 'food', 'ration', 'welfare',
    'development', 'social', 'security', 'women', 'child', 'children', 'family']);
  const genericDescriptorTokens = new Set(['gramin', 'pradhan', 'mantri', 'minister',
    'prime', 'shri', 'sri', 'bharat', 'indian']);
  const standaloneBlockedTokens = new Set([...genericFirstTokens, ...genericSchemeNouns,
    ...commonEnglishTokens, ...genericDescriptorTokens]);

  // ONE canonical token fold for scheme matching, applied to BOTH the
  // question tokens and the alias tokens (never to normal() globally):
  // doubled vowels collapse (aa->a, ee->i, oo->u) and w folds to v.
  // jeevan->jivan, awa(a)s/aawas->avas, abhiyaan->abhiyan, yojana unchanged.
  const foldSchemeToken = (word) => word.replace(/w/g, 'v')
    .replace(/aa+/g, 'a').replace(/ee+/g, 'i').replace(/oo+/g, 'u');
  const foldSchemeTokens = (phrase) => String(phrase ?? '').split(' ')
    .filter(Boolean).map(foldSchemeToken);

  function editDistance(a, b) {
    if (Math.abs(a.length - b.length) > 1) return 2;
    let previous = Array.from({length: b.length + 1}, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const current = [i];
      let rowMin = i;
      for (let j = 1; j <= b.length; j++) {
        current[j] = Math.min(previous[j] + 1, current[j - 1] + 1,
          previous[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        rowMin = Math.min(rowMin, current[j]);
      }
      if (rowMin > 1) return 2;
      previous = current;
    }
    return previous[b.length];
  }

  // Token-based scheme matching on folded tokens: an alias matches when its
  // folded token sequence appears contiguously in the folded question
  // tokens, each token equal or — for tokens of length >= 5 only — within
  // edit distance 1 (yojna ~ yojana).
  const schemeTokenMatches = (questionToken, aliasToken) => questionToken === aliasToken ||
    (questionToken.length >= 5 && aliasToken.length >= 5 &&
      editDistance(questionToken, aliasToken) <= 1);
  function schemeAliasMatches(questionTokens, alias) {
    const aliasTokens = foldSchemeTokens(alias);
    if (!aliasTokens.length || aliasTokens.length > questionTokens.length) return false;
    for (let start = 0; start + aliasTokens.length <= questionTokens.length; start++) {
      if (aliasTokens.every((token, offset) =>
        schemeTokenMatches(questionTokens[start + offset], token))) return true;
    }
    return false;
  }

  function schemeNameAliases(rawName) {
    const raw = String(rawName ?? '');
    const paren = raw.match(/\(([^)]+)\)/)?.[1];
    const baseRaw = raw.replace(/\(.*?\)/g, '').trim();
    const base = normal(baseRaw);
    const tokens = base.split(' ').filter(Boolean);
    const aliases = new Set();
    // De-doubled-vowel variant of an alias (awaas -> awas), so citizens who
    // type the common single-vowel spelling still match the official name.
    const dedoubled = (alias) => alias.split(' ')
      .map((word) => word.replace(/([aeiou])\1+/g, '$1')).join(' ');
    const add = (alias) => {
      if (!alias) return;
      aliases.add(alias);
      const variant = dedoubled(alias);
      if (variant !== alias) aliases.add(variant);
    };
    if (base) add(base);
    if (tokens.length > 1) add(tokens.join(''));
    if (tokens.length >= 2) {
      add(tokens.map((word) => word[0]).join(''));
      add(tokens.slice(0, 2).join(' '));
    }
    if (tokens.length && tokens[0].length >= 4 && !genericFirstTokens.has(tokens[0]) &&
        !standaloneBlockedTokens.has(tokens[0])) {
      add(tokens[0]);
    }
    // Natural name forms: every adjacent two-token pair — which includes the
    // last-two-token suffix (National Health Mission -> 'health mission',
    // Jal Jeevan Mission -> 'jeevan mission', Samagra Shiksha Abhiyan ->
    // 'shiksha abhiyan', Pradhan Mantri Awaas Yojana-Gramin -> 'awaas yojana').
    // A pair is registered only when at least one of its tokens is
    // distinctive (outside the generic-word set), so a bare generic word
    // such as 'mission' or 'yojana' alone can never match.
    if (tokens.length >= 2) {
      for (let i = 0; i + 1 < tokens.length; i++) {
        const pair = tokens.slice(i, i + 2);
        if (pair.some((word) => !genericFirstTokens.has(word))) add(pair.join(' '));
      }
    }
    // Core-token aliases: every non-generic, non-common-English token of
    // the name stands alone (awaas, shiksha, jeevan) and pairs with each
    // generic scheme noun (awas scheme, shiksha scheme), so a citizen who
    // names only the distinctive core — with or without a generic noun —
    // still matches. Blocked words (health, gramin, mission, yojana,
    // abhiyan, …) never become standalone aliases.
    for (const core of tokens) {
      if (core.length < 4 || standaloneBlockedTokens.has(core)) continue;
      add(core);
      for (const noun of genericSchemeNouns) add(core + ' ' + noun);
    }
    // Abbreviated-honorific form: the initials of the leading tokens plus a
    // later distinctive core token (Pradhan Mantri Awaas … -> 'pm awaas',
    // de-doubled to 'pm awas', as in 'PM Awas').
    for (let i = 2; i < tokens.length; i++) {
      const core = tokens[i];
      if (core.length < 4 || genericFirstTokens.has(core) || genericSchemeNouns.has(core)) continue;
      add(tokens.slice(0, i).map((word) => word[0]).join('') + ' ' + core);
    }
    if (baseRaw.includes('-')) {
      const parts = baseRaw.split('-').map((part) => normal(part)).filter(Boolean);
      if (parts.length >= 2) {
        const before = parts[0];
        const afterInitial = parts[1][0];
        if (before) add(before);
        if (before && afterInitial) {
          add(before + afterInitial);
          add(before + ' ' + afterInitial);
        }
        add(parts.join(''));
        add(parts.join(' '));
      }
    }
    // The parenthetical acronym is itself an alias source: expand it with
    // the same machinery so 'PMAY-Gramin' also yields pmay / pmay g / pmayg.
    if (paren && normal(paren)) {
      for (const alias of schemeNameAliases(paren)) add(alias);
    }
    // Joined pair-level forms: citizens also write a multi-token name as a
    // single word (healthmission, awasyojana, shikshaabhiyan, jaljeevan),
    // which the token-based matcher can only see if the joined form is
    // itself a one-token alias. Register the concatenation of EVERY
    // multi-token alias built above (full name, adjacent pairs, core +
    // generic-noun pairs, honorific forms, hyphen forms, acronym forms),
    // plus the concatenation of every contiguous run of >= 3 tokens of the
    // full name (pradhan mantri awa(a)s -> pradhanmantriawas). The existing
    // generic guard is kept: a join is skipped when every one of its tokens
    // is a generic first token, and a bare generic word can never equal a
    // multi-token concatenation, so generic concepts still match nothing.
    const addJoined = (parts) => {
      if (parts.length < 2) return;
      if (parts.every((word) => genericFirstTokens.has(word))) return;
      add(parts.join(''));
    };
    for (const alias of [...aliases]) addJoined(alias.split(' ').filter(Boolean));
    for (let start = 0; start < tokens.length; start++) {
      for (let end = start + 3; end <= tokens.length; end++) {
        addJoined(tokens.slice(start, end));
      }
    }
    return [...aliases].filter((alias) => alias.length >= 2);
  }

  // Scheme-matching tokenisation: like foldSchemeTokens, except that a run
  // of >= 2 consecutive single-letter tokens is collapsed into one joined
  // token (N H M -> nhm), mirroring the dotted-initial collapse in normal()
  // so spaced initials can match the initials aliases (nhm, ssa, pmay,
  // jjm). Isolated single letters and every other token pass through
  // unchanged. Used only by the two scheme-matching lookups below, so no
  // other matching path sees the collapsed stream.
  const schemeQuestionTokens = (text) => {
    const collapsed = [];
    let run = [];
    const flush = () => {
      if (run.length >= 2) collapsed.push(run.join(''));
      else collapsed.push(...run);
      run = [];
    };
    for (const token of foldSchemeTokens(text)) {
      if (Array.from(token).length === 1) run.push(token);
      else { flush(); collapsed.push(token); }
    }
    flush();
    return collapsed;
  };

  function namedNotCoveredScheme(chain, text) {
    const chained = rows(chain?.schemes).map((scheme) =>
      normal(String(scheme.name ?? '').replace(/\(.*?\)/g, '')));
    const questionTokens = schemeQuestionTokens(text);
    return notCoveredSchemes(chain).find((name) => {
      const item = normal(name);
      if (!item || chained.some((entry) => entry && (has(entry, item) || has(item, entry)))) return false;
      return schemeNameAliases(name).some((alias) => schemeAliasMatches(questionTokens, alias));
    }) ?? null;
  }

  function namedChainedScheme(chain, text) {
    const questionTokens = schemeQuestionTokens(text);
    return rows(chain?.schemes).find((scheme) =>
      schemeNameAliases(scheme.name).some((alias) => schemeAliasMatches(questionTokens, alias)))?.name ?? null;
  }

  function scopeCorrection(db, topic, district, schemeScope, wording = {}) {
    const chain = db?.detection?.chain;
    const gap = typeof chain?.notCovered === 'string' && chain.notCovered ? chain.notCovered :
      notCoveredSchemes(chain).join('; ');
    if (schemeScope?.notCoveredScheme) {
      return response('limited', topic,
        wording.notCoveredSummary ?? ('The figures in this release are state-level totals for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + schemeScope.notCoveredScheme + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide figures are shown for it here.'),
        [], wording.notCoveredNext ?? 'Check Money trail → Not yet covered for the schemes awaiting a chain.',
        gap ? [gap] : []);
    }
    if (district) {
      return uncertainty(topic,
        wording.districtSummary ?? ('The figures in this release are state-level totals for Tamil Nadu as a whole. ' +
          'This release has no breakdown for ' + district + ' — the state-level figures must not be read as ' +
          district + ' figures.'),
        wording.districtNext ?? 'Ask the district implementing office for district-level records.');
    }
    return null;
  }

  function scopePrefix(schemeScope, wording = {}) {
    if (!schemeScope?.coveredScheme) return '';
    return wording.coveredPrefix ?? ('The figures in this release are state-level totals for Tamil Nadu as a whole, ' +
      'not broken down by scheme — they are not ' + schemeScope.coveredScheme + ' figures. ');
  }

  function chainAnswer(db, context = {}) {
    const chain = db.detection?.chain;
    if (!chain) return uncertainty('chain', 'This release has no money-chain record.',
      'Check the CAG SFAR SNA chapter and the PFMS/JJM public reports for dated evidence points.');
    const chainedScheme = rows(chain.schemes)[0];
    const schemeScope = {
      notCoveredScheme: context.notCoveredScheme ?? context.schemeScope?.notCoveredScheme ?? null,
      coveredScheme: context.coveredScheme ?? context.schemeScope?.coveredScheme ?? null,
    };
    const correction = scopeCorrection(db, 'chain', context.district, schemeScope, {
      districtSummary: 'The money-chain figures in this release are state-level: the state anchors cover all Centrally ' +
        'Sponsored Schemes in Tamil Nadu combined, and the one chained scheme is tracked for the State as ' +
        'a whole. This release has no money chain for ' + context.district + '.',
      districtNext: 'Ask the district implementing office for its scheme-wise SNA balances and treasury release records.',
      notCoveredSummary: 'The money chain in this snapshot covers ' + (chainedScheme?.name ?? 'one scheme') + ' only. ' +
          (schemeScope.notCoveredScheme ?? '') + ' is not yet chained — it is listed under Money trail → Not yet covered, ' +
          'so no chain figures are shown for it here.',
      notCoveredNext: 'Check Money trail → Not yet covered for the schemes awaiting a chain, and the ' +
          (chainedScheme?.name ?? 'chained scheme') + ' chain for the one scheme covered.',
    });
    if (correction) return correction;
    const anchors = chain.stateAnchors ?? {};
    const scheme = chainedScheme;
    const facts = [];
    const gaps = [];
    if (anchors.snaUnspent) {
      facts.push(evidence('Unspent in Single Nodal Agency accounts · all Centrally Sponsored Schemes',
        money(anchors.snaUnspent.valueCr), anchors.snaUnspent.asOn,
        'Single Nodal Agencies / implementing departments for Centrally Sponsored Schemes in Tamil Nadu',
        anchors.snaUnspent.evidence));
    }
    if (anchors.transferDelays) {
      facts.push(evidence('Delays transferring funds from the treasury to SNA accounts',
        anchors.transferDelays.sharedSchemes + '; ' + anchors.transferDelays.centralSectorSchemes,
        anchors.transferDelays.period, 'State treasury / Finance Department', anchors.transferDelays.evidence));
    }
    if (anchors.cssReleasesToState) {
      facts.push(evidence('Releases by the Centre to Tamil Nadu · all Centrally Sponsored Schemes',
        rows(anchors.cssReleasesToState.series).map((row) => row.period + ': ' + money(row.valueCr)).join('; '),
        null, 'Government of India (releasing ministries; PFMS-sourced, as answered in Parliament)',
        anchors.cssReleasesToState.evidence));
    }
    if (scheme) {
      const hopNames = {allocated: 'Allocated (Centre share)', released_centre: 'Released by Centre',
        received_state: 'Received by State', transferred_sna: 'Transferred to SNA', spent: 'Spent (Centre share)'};
      for (const hop of rows(scheme.hops)) {
        const label = (hopNames[hop.hop] ?? hop.hop) + ' · ' + scheme.name;
        if (hop.status === 'evidenced' && isNumber(hop.valueCr)) {
          facts.push(evidence(label, money(hop.valueCr), hop.period, null, hop.evidence,
            {note: hop.note ?? null}));
        } else {
          gaps.push(label + ' is not published: ' + hop.note);
        }
      }
      gaps.push('Year-labelling caution for the ' + scheme.name + ' snapshot: ' + scheme.yearLabellingCaution);
    }
    if (anchors.transferredToSna) {
      gaps.push('Transferred to SNA (all schemes): no verified total is published in this dataset — a point evidence gap, not a value.' +
        (anchors.transferredToSna.note ? ' ' + anchors.transferredToSna.note : ''));
    }
    const snippetLevel = (entries) => (entries ?? []).some((entry) => /snippet|search.result/i.test(entry?.locator ?? ''));
    const snippetParts = [];
    if (snippetLevel(anchors.cssReleasesToState?.evidence)) {
      snippetParts.push('the CSS release totals from Lok Sabha UQ 142');
    }
    if (rows(scheme?.hops).some((hop) => snippetLevel(hop.evidence))) snippetParts.push('the JJM PIB series');
    if (snippetParts.length) {
      gaps.push('Some chain figures rest on snippet-level evidence: ' + snippetParts.join(' and ') +
        ' were seen in search-result text, not opened in full — as disclosed in their source locators.');
    }
    const summary = join([
      context.snaTransfer ? 'Transferred to SNA: no verified total is published in this dataset — that hop is a point evidence gap, not a value, for the scheme asked about and for schemes combined.' : null,
      'The money stops being publicly visible in the middle of the chain.',
      anchors.snaUnspent ? money(anchors.snaUnspent.valueCr) + ' lay unspent in Single Nodal Agency accounts at ' +
        anchors.snaUnspent.asOn + ' (all Centrally Sponsored Schemes combined).' : null,
      scheme ? 'For ' + scheme.name + ', allocation, central release and spending are evidenced, while receipt by the State and transfer to the SNA are not published.' : null]);
    return response('limited', 'chain', summary, facts,
      'Ask the Finance Department for scheme-wise SNA balances and treasury-to-SNA transfer dates, and check the next CAG SFAR SNA chapter.', gaps);
  }

  function exceptionsAnswer(db, district, scheme = {}) {
    const flags = detFlags(db, 'exceptions');
    if (!flags.length) return uncertainty('exceptions', 'This release has no exception flags.',
      'Check the latest CAG State Finances Audit Report for newly tabled findings.');
    const correction = scopeCorrection(db, 'exceptions', district, scheme, {
      notCoveredSummary: 'The exception flags in this release are state-level audit findings for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + (scheme.notCoveredScheme ?? '') + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide exception ' +
          'figures are shown for it here.',
      notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or open the ' +
          'exception inbox for the state-level flags.',
      districtSummary: 'The exception flags in this release are state-level audit findings for Tamil Nadu as a whole. ' +
        'This release has no exception breakdown for ' + district + ' — the state-level figures must not ' +
        'be read as ' + district + ' figures.',
      districtNext: 'Open the exception inbox for the state-level flags, or ask the district implementing office for district-level audit records.',
    });
    if (correction) return correction;
    const counts = {};
    for (const flag of flags) counts[flag.epistemicLabel] = (counts[flag.epistemicLabel] ?? 0) + 1;
    const countText = Object.entries(counts).map(([label, n]) =>
      n + ' ' + (labelWords[label] ?? label).toLowerCase()).join(', ');
    const top = [...flags].filter((flag) => isNumber(flag.amountAtRiskCr))
      .sort((a, b) => b.amountAtRiskCr - a.amountAtRiskCr).slice(0, 4);
    const facts = top.map((flag) => evidence(flag.title + ' · ' + (labelWords[flag.epistemicLabel] ?? flag.epistemicLabel),
      money(flag.amountAtRiskCr), flag.period, flag.responsibleUnit, flag.evidence, {recordId: flag.id}));
    const summary = scopePrefix(scheme, {coveredPrefix: 'The exception flags are state-level audit findings for ' +
        'Tamil Nadu as a whole, not broken down by scheme — they are not ' + (scheme.coveredScheme ?? '') +
        ' figures. '}) +
      'The exception inbox holds ' + flags.length + ' flags from cited audit records: ' + countText + '.' +
      (top.length ? ' The largest amount attached to a single flag is ' + money(top[0].amountAtRiskCr) +
        ' (' + top[0].title + ').' : '') +
      ' A risk signal is a prompt to check, not a finding of wrongdoing.';
    return response('limited', 'exceptions', summary, facts,
      'Open the exception inbox for each flag’s rule, threshold source, ageing and evidence trail.',
      uniq(top.map((flag) => flag.gap)));
  }

  function obligationsAnswer(db, district, scheme = {}) {
    const flags = detFlags(db, 'obligations');
    if (!flags.length) return uncertainty('obligations', 'This release has no pending-proof records.',
      'Check the quality-of-accounts chapter of the latest CAG State Finances Audit Report.');
    const correction = scopeCorrection(db, 'obligations', district, scheme, {
      notCoveredSummary: 'The pending-proof records in this release are state-level totals for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + (scheme.notCoveredScheme ?? '') + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide pending-proof ' +
          'figures are shown for it here.',
      notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or open the ' +
          'obligations inbox for the state-level records.',
      districtSummary: 'The pending-proof records in this release are state-level totals for Tamil Nadu as a whole. ' +
        'This release has no pending-proof breakdown for ' + district + ' — the state-level figures must ' +
        'not be read as ' + district + ' figures.',
      districtNext: 'Open the obligations inbox for the state-level records, or ask the district implementing office for its district-level pending-proof register.',
    });
    if (correction) return correction;
    const facts = flags.map((flag) => evidence(flag.title,
      isNumber(flag.amountAtRiskCr) ? money(flag.amountAtRiskCr) : flag.amountNote,
      flag.period, flag.responsibleUnit, flag.evidence, {recordId: flag.id}));
    const ucs = byId(flags, 'pending-utilisation-certificates');
    const ucSeries = rows(ucs?.series);
    const ageing = ucSeries.length >= 2 ? ' Utilisation certificates worsened within a year: ' +
      ucSeries[0].note + '; ' + ucSeries[ucSeries.length - 1].note + '.' : '';
    const summary = scopePrefix(scheme, {coveredPrefix: 'The pending-proof records are state-level totals for ' +
        'Tamil Nadu as a whole, not broken down by scheme — they are not ' + (scheme.coveredScheme ?? '') +
        ' figures. '}) +
      'These are amounts spent or authorised whose proof or regularisation is still pending: ' +
      flags.map((flag) => flag.title.toLowerCase() +
        (isNumber(flag.amountAtRiskCr) ? ' (' + money(flag.amountAtRiskCr) + ')' : '')).join('; ') + '.' + ageing;
    return response('limited', 'obligations', summary, facts,
      'Ask the responsible departments for the pending-proof register held against Accountant General records, by department and year of grant, and the regularisation status of each item.',
      uniq(flags.map((flag) => flag.gap)));
  }

  function paceAnswer(db, district, scheme = {}) {
    const correction = scopeCorrection(db, 'pace', district, scheme, {
      notCoveredSummary: 'The pace figures in this release are state-level totals for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + (scheme.notCoveredScheme ?? '') + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide pace ' +
          'figures are shown for it here.',
      notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or open the ' +
          'pace monitor for the state-level figures.',
      districtSummary: 'The pace figures in this release are state-level totals for Tamil Nadu as a whole. ' +
        'This release has no pace breakdown for ' + district + ' — the state-level figures must not ' +
        'be read as ' + district + ' figures.',
      districtNext: 'Open the pace monitor for the state-level figures, or ask the district implementing office for district-level accounts.',
    });
    if (correction) return correction;
    const finance = db.finance;
    const metrics = rows(finance?.metrics);
    const deficit = byId(metrics, 'fiscalBalance');
    const grantsMetric = byId(metrics, 'grants');
    const expenditure = byId(metrics, 'totalExpenditure');
    if (!finance || !deficit || !grantsMetric) return uncertainty('pace',
      'This release has no monthly accounts to compute pace from.',
      'Check the Tamil Nadu Principal Accountant General’s next Accounts at a Glance.');
    // Pace formula shared with src/app.js (paceOf): pace = |actual| / |budget| × 100,
    // the share of the annual estimate reached at the snapshot point.
    const pace = (metric) => isNumber(metric.actual) && isNumber(metric.budget) && metric.budget !== 0 ?
      Math.abs(metric.actual) / Math.abs(metric.budget) * 100 : null;
    const deficitPace = pace(deficit);
    const grantsPace = pace(grantsMetric);
    const expenditurePace = expenditure ? pace(expenditure) : null;
    const pct = (value) => value == null ? null : duration.format(Math.round(value * 10) / 10) + '%';
    const absMoney = (value) => isNumber(value) ? '₹' + amounts.format(Math.abs(value)) + ' crore' : 'Unavailable';
    const src = financeSource(finance, deficit);
    // How far into the year the accounts reach, and the even share for that many months.
    const month = (finance.period ?? '').match(/([A-Z][a-z]+) \d{4}$/)?.[1] ?? 'the latest month';
    const count = rows(finance.months).length, even = count / 12 * 100;
    const tempo = deficitPace == null ? 'not compared' : deficitPace < even - 5 ? 'slower-than-estimate accumulation' :
      deficitPace > even + 5 ? 'faster-than-estimate accumulation' : 'close to an even pace';
    const facts = [
      evidence('Fiscal deficit · share of the annual estimate reached by ' + month,
        deficitPace == null ? 'Unavailable' : pct(deficitPace) + ' (' +
          absMoney(deficit.actual) + ' of a ' + absMoney(deficit.budget) + ' annual estimate)',
        finance.period, finance.source?.publisher, src, {numericValue: deficitPace, unit: '% of annual estimate', recordId: 'fiscalBalance'}),
      ...(expenditure ? [evidence('Total expenditure · share of the annual estimate reached by ' + month,
        expenditurePace == null ? 'Unavailable' : pct(expenditurePace) + ' (' +
          money(expenditure.actual) + ' of a ' + money(expenditure.budget) + ' annual estimate)',
        finance.period, finance.source?.publisher, financeSource(finance, expenditure),
        {numericValue: expenditurePace, unit: '% of annual estimate', recordId: 'totalExpenditure'})] : []),
      evidence('Grants-in-aid and contributions received (from the Centre) · share of the annual estimate reached by ' + month,
        grantsPace == null ? 'Unavailable' : pct(grantsPace) + ' (' +
          money(grantsMetric.actual) + ' of a ' + money(grantsMetric.budget) + ' annual estimate)',
        finance.period, finance.source?.publisher, financeSource(finance, grantsMetric),
        {numericValue: grantsPace, unit: '% of annual estimate', recordId: 'grants'}),
      evidence('Grants-in-aid and contributions received (from the Centre) · same point last year', money(grantsMetric.prior),
        (finance.period ?? '').replace(/20\d{2}$/, finance.priorStart?.slice(0, 4) ?? 'prior year'),
        finance.source?.publisher, financeSource(finance, grantsMetric),
        {numericValue: grantsMetric.prior, unit: finance.unit ?? '₹ crore', recordId: 'grants'}),
    ];
    const summary = scopePrefix(scheme, {coveredPrefix: 'The pace figures in this release are state-level totals for ' +
        'Tamil Nadu as a whole, not broken down by scheme — they are not ' + (scheme.coveredScheme ?? '') +
        ' figures. '}) + join(['After ' + count + ' of 12 months (' + finance.period + '), the fiscal deficit had reached ' +
      (pct(deficitPace) ?? 'an unavailable share') + ' of its annual estimate — ' + tempo + ' against an even share of ' + pct(even) + ', not a risk in itself.',
      expenditure ? 'Total expenditure had reached ' + (pct(expenditurePace) ?? 'an unavailable share') +
        ' of its annual estimate.' : null,
      'Grants-in-aid and contributions received (from the Centre) had reached ' +
        (pct(grantsPace) ?? 'an unavailable share') + ' of the annual estimate (' + money(grantsMetric.actual) +
        '), compared with ' + money(grantsMetric.prior) + ' at the same point last year.',
      'The ±5-point band around that even share is a dashboard pace convention (adapted from PEFA PI-1’s ' +
        'full-year test — PEFA does not define a band for part of a year). A pace signal is a prompt to check timing, not a finding.']);
    return response('limited', 'pace', summary, facts,
      'Check the next Accounts at a Glance for the next month and any revised figures.',
      ['Prior-year annual estimates are not published in this snapshot, so the prior-year comparison is by amount, not by share of last year’s estimate.',
        'Head-level monthly data is not published; pace is monitored at aggregate level only, and the FY2026-27 year-end (March loading) is not yet observable in this snapshot.']);
  }

  function debtAnswer(db, district, scheme = {}) {
    const correction = scopeCorrection(db, 'debt', district, scheme, {
      notCoveredSummary: 'The debt records in this release are state-level totals for Tamil Nadu as a whole, ' +
          'not broken down by scheme. ' + (scheme.notCoveredScheme ?? '') + ' is not covered by scheme in this ' +
          'snapshot — it is listed under Money trail → Not yet covered, so no statewide debt ' +
          'figures are shown for it here.',
      notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or check the ' +
          'state-level debt records.',
      districtSummary: 'The debt records in this release are state-level totals for Tamil Nadu as a whole. ' +
        'This release has no debt breakdown for ' + district + ' — the state-level figures must not ' +
        'be read as ' + district + ' figures.',
      districtNext: 'Ask the district implementing office for district-level records, or check the state-level debt records.',
    });
    if (correction) return correction;
    const facts = [];
    const closest = [];
    const guarantees = byId(detFlags(db, 'exceptions'), 'guarantees-surge');
    if (guarantees && isNumber(guarantees.amountAtRiskCr)) {
      facts.push(evidence('Outstanding guarantees', money(guarantees.amountAtRiskCr), guarantees.period,
        guarantees.responsibleUnit, guarantees.evidence, {recordId: guarantees.id}));
      closest.push('outstanding guarantees of ' + money(guarantees.amountAtRiskCr) + ' (' + guarantees.period + ')');
    }
    const offBudget = byId(detFlags(db, 'exceptions'), 'off-budget-borrowings');
    const adjusted = rows(offBudget?.series).find((row) => /gsdp/i.test(row.unit ?? ''));
    if (offBudget && adjusted && isNumber(adjusted.value)) {
      facts.push(evidence('CAG-adjusted total liabilities, including off-budget borrowings',
        amounts.format(adjusted.value) + '% of GSDP', offBudget.period, offBudget.responsibleUnit,
        offBudget.evidence, {recordId: offBudget.id}));
      closest.push('CAG-adjusted total liabilities of ' + amounts.format(adjusted.value) + '% of GSDP (' +
        offBudget.period + ', inside the off-budget-borrowings flag)');
    }
    const finance = db.finance;
    const interest = byId(rows(finance?.metrics), 'interest');
    if (finance && interest && isNumber(interest.actual)) {
      facts.push(evidence('Interest payments', money(interest.actual), finance.period,
        finance.source?.publisher, financeSource(finance, interest), {recordId: 'interest'}));
      closest.push('interest payments of ' + money(interest.actual) + ' in ' + finance.period + ' (Finances)');
    }
    const summary = scopePrefix(scheme, {coveredPrefix: 'The debt records in this release are state-level totals for ' +
        'Tamil Nadu as a whole, not broken down by scheme — they are not ' + (scheme.coveredScheme ?? '') +
        ' figures. '}) + join([
      'This snapshot does not yet hold a Tamil Nadu debt (outstanding liabilities) figure — that series has not been added.',
      'The fiscal deficit shown in Finances is one year’s shortfall, not the total debt.',
      closest.length ? 'The closest records held are: ' + closest.join('; ') + '.' : null]);
    return response('limited', 'debt', summary, facts,
      'Check the CAG State Finances Audit Report and the Finance Accounts statement of liabilities for the outstanding-liabilities series.',
      ['No outstanding-liabilities (total debt) figure is held in this snapshot.']);
  }

  function sectorMoneyAnswer(db, sector, text) {
    const chain = db.detection?.chain;
    const named = namedNotCoveredScheme(chain, text) ??
      (sector.id === 'education' ? notCoveredSchemes(chain).find((name) => /samagra/i.test(name)) ?? null : null);
    const label = sector.id === 'education' ? 'education' : (sector.name ?? sector.id).toLowerCase();
    const src = sources(sector.sources);
    const facts = src.length && sector.value != null ?
      [evidence(sector.metric + ' — the only ' + label + ' record held, not spending data', sector.value,
        sector.period, sector.agency, src, {recordId: sector.id})] : [];
    const summary = join([
      'This snapshot does not contain ' + label + ' spending by scheme or district.',
      named ? 'The ' + named + ' money chain is not yet covered (see Money trail → Not yet covered).' : null,
      facts.length ? 'The only ' + label + ' record held is the ' +
        sector.metric.charAt(0).toLowerCase() + sector.metric.slice(1) + ', ' + sector.value + ' (' +
        sector.period + ') — offered as a separate fact, not as the answer to a spending question.' : null]);
    const gaps = ['No ' + label + ' spending by scheme or district is held in this snapshot.'];
    if (named && typeof chain?.notCovered === 'string') gaps.push(chain.notCovered);
    return response('limited', 'sector', summary, facts,
      'Check Money trail → Not yet covered for scheme coverage, and the department’s budget and accounts for spending by scheme and district.', gaps);
  }

  function answer(db, question, input) {
    const text = normal(question);
    if (!text) return response('clarify', 'help', 'Ask about a financial account, scheme, work, district, or office.',
      [], 'For example, ask about the grants comparison, Basin Bridge bid window, or a named Assembly constituency.');
    const records = releaseRecords(db);
    const district = quote(input.district) ?? inferDistrict(text, districtNames(db, records));
    const constituency = quote(input.constituency);
    const notCoveredScheme = namedNotCoveredScheme(db.detection?.chain, text);
    const schemeScope = {notCoveredScheme, coveredScheme: namedChainedScheme(db.detection?.chain, text)};
    const moneyIntent = /\b(money|spend|spent|spending|expenditure|fund|funds|funding|budget|allocation|allocated|cost)\b/.test(text);
    const mla = /\b(mla|mlas|assembly member|legislative assembly member|assembly constituency|election winner)\b/.test(text);
    const collector = /\b(collector|district magistrate)\b/.test(text) &&
      (/\b(who is|who was|name|current)\b/.test(text) || /^district collector\b/.test(text));
    const police = /\b(police chief|superintendent of police|police commissioner|commissioner of police|sp of)\b/.test(text);
    const minister = /\b(minister|ministerial portfolio|cabinet|chief minister|cm)\b/.test(text);
    const namedMinister = minister ? ministerScope(text, rosterRows(db, 'minister')) : null;
    if (mla || constituency && /\b(who|member|representative)\b/.test(text)) {
      return officeAnswer(db, 'mla', text, district, constituency);
    }
    if (police) return officeAnswer(db, 'police', text, district, constituency);
    if (collector && !input.workId && !input.schemeId) return officeAnswer(db, 'collector', text, district, constituency);
    if (minister && !/\b(since|after|under)\b/.test(text)) {
      return officeAnswer(db, 'minister', text, district, constituency, namedMinister);
    }
    for (const [key, list] of [['workId', records.works], ['schemeId', records.schemes], ['sectorId', records.sectors]]) {
      if (quote(input[key]) && !byId(list, input[key])) {
        return uncertainty('scope', 'The selected record is outside this release.',
          'Choose an existing record from the casebook, schemes, or sectors.');
      }
    }
    if (input.workId) return caseAnswer(byId(records.works, input.workId), text, quote(input.district));
    if (input.schemeId) return schemeAnswer(byId(records.schemes, input.schemeId), text, district, records);
    if (input.sectorId) {
      const sector = byId(records.sectors, input.sectorId);
      if (moneyIntent) return sectorMoneyAnswer(db, sector, text);
      return sectorAnswer(sector, text, district);
    }
    if (/\b(on pace|pace of (?:spending|receipts)|spending pace|deficit tracking|how is the deficit|monthly pace|pace monitor|half year pace|how much of the budget|budget has been spent|spent by (?:january|february|march|april|may|june|july|august|september|october|november|december))\b/.test(text)) {
      return paceAnswer(db, district, schemeScope);
    }
    if (/\b(?:transferred|transfer|sent|moved|paid|reached|arrived)\b.{0,40}\b(?:sna|single nodal agency)\b|\b(?:sna|single nodal agency)\b.{0,30}\b(?:transfer|transferred|balance|reached|arrived)\b/.test(text)) {
      return chainAnswer(db, {district, notCoveredScheme, schemeScope, snaTransfer: true});
    }
    if (/\b(where did the money stop|money stop|money trail|money chain|single nodal agency|unspent.{0,30}\bsna\b|\bsna\b.{0,30}unspent)\b/.test(text)) {
      return chainAnswer(db, {district, notCoveredScheme, schemeScope});
    }
    if (/\b(which proofs are pending|proofs? (?:are )?pending|pending proofs?|utilisation certificates?|utilization certificates?|unadjusted (?:temporary )?advances|temporary advances|unregularised excess|unregularized excess|audit paragraphs? (?:pending|discussed|awaiting))\b/.test(text)) {
      return obligationsAnswer(db, district, schemeScope);
    }
    if (/\b(what problems|problems (?:have been|were) found|problems found|red flags?|exceptions?|exception inbox|auditor|cag|comptroller and auditor general|audit findings?|found wrong)\b/.test(text)) {
      return exceptionsAnswer(db, district, schemeScope);
    }
    if (schemeScope.coveredScheme) {
      const coveredMetrics = financeMatches(text, rows(db.finance?.metrics));
      if (coveredMetrics.length) return financeAnswer(db.finance, coveredMetrics, text, district, constituency, schemeScope, db);
    }
    const works = matchRecords(text, records.works, workAliases, ['id', 'title']);
    if (works.length === 1) return caseAnswer(works[0], text, district);
    const schemes = matchRecords(text, records.schemes, schemeAliases, ['id', 'name']);
    if (schemes.length === 1) return schemeAnswer(schemes[0], text, district, records);
    if (/\b(debt|borrow(?:ed|ing|ings?)?|outstanding liabilities)\b/.test(text) && !/\boff budget\b/.test(text)) {
      return debtAnswer(db, district, schemeScope);
    }
    if (moneyIntent) {
      const moneySectors = matchRecords(text, records.sectors, sectorAliases, ['id', 'name', 'metric']);
      if (moneySectors.length === 1) return sectorMoneyAnswer(db, moneySectors[0], text);
      if (notCoveredScheme) return chainAnswer(db, {district, notCoveredScheme, schemeScope});
    }
    const metrics = financeMatches(text, rows(db.finance?.metrics));
    if (metrics.length) return financeAnswer(db.finance, metrics, text, district, constituency, schemeScope, db);
    const sectors = matchRecords(text, records.sectors, sectorAliases, ['id', 'name', 'metric']);
    if (sectors.length === 1) {
      // A named not-covered scheme takes precedence over the sector route:
      // never serve a sector indicator as a supported answer to a question
      // that names a scheme this snapshot does not cover by scheme.
      if (notCoveredScheme) {
        const correction = scopeCorrection(db, 'sector', district, schemeScope, {
          notCoveredSummary: 'The sector figures in this release are state-level indicators for Tamil Nadu ' +
            'as a whole, not broken down by scheme. ' + notCoveredScheme + ' is not covered by scheme in this ' +
            'snapshot — it is listed under Money trail → Not yet covered, so no sector indicator is shown ' +
            'as an answer about it here.',
          notCoveredNext: 'Open Money trail → Not yet covered for the schemes awaiting a chain, or ask ' +
            'about the sector without naming that scheme for the state-level indicator.',
        });
        if (correction) return correction;
      }
      return sectorAnswer(sectors[0], text, district);
    }
    if (district) return localAnswer(db, district, records);
    if (has(text, 'magalir')) return response('clarify', 'scheme',
      'Which Magalir record do you mean? The ₹1,000 transfer, ₹2,500 pledge, and Vetri Magalir livestock scheme have separate evidence.',
      [], 'Include the programme name or benefit amount.');
    if (/\b(my district|my constituency|my mla|my ward|local area)\b/.test(text)) {
      return response('clarify', 'scope', 'Give the district, constituency, or work name.',
        [], 'Select the geographic scope or enter its exact name in the question.');
    }
    if (/\b(finance|accounts|money received|money spent|public money|state budget)\b/.test(text)) {
      const aliases = ['revenueReceipts', 'totalReceipts', 'totalExpenditure'];
      return financeAnswer(db.finance, rows(db.finance?.metrics).filter((item) => aliases.includes(item.id)),
        text, district, constituency, schemeScope, db);
    }
    return uncertainty('unknown', 'This release does not contain a matching source for that question.',
      'Name a tracked scheme, account, sector, office, or case — or open the Exception inbox to see the problems already flagged from audit records. Include the district or constituency for local questions.');
  }

  function ledgerAnswer(db, question, scope = {}) {
    const input = Object.fromEntries(['workId', 'schemeId', 'sectorId', 'district', 'constituency']
      .flatMap((key) => quote(scope?.[key]) ? [[key, quote(scope[key])]] : []));
    const clean = typeof question === 'string' ? question.trim() : '';
    const result = clean.length > 500 ? response('clarify', 'help', 'Ask one question in 500 characters or fewer.') :
      answer(db ?? {}, clean, input);
    return {schemaVersion: 1, question: clean, asOf: db?.context?.reviewed ?? db?.finance?.reviewed ?? null,
      scope: input, ...result};
  }

  function ledgerAlerts(db = {}) {
    const finance = db.finance ?? {};
    const financeOffice = finance.source?.publisher ?? null;
    const records = releaseRecords(db);
    const alerts = [];
    const make = (id, kind, title, summary, period, office, src, nextAction, extra = {}) => ({
      id, kind, title, summary, period: period ?? null, office, nextAction, sources: src, ...extra,
    });
    const grants = byId(rows(finance.metrics), 'grants');
    const prior = grants?.prior;
    const actual = grants?.actual;
    const percChange = isNumber(actual) && isNumber(prior) && prior > 0 ? 100 * (actual - prior) / prior : null;
    const financialPeriod = finance.end ?? finance.period;
    const grantSources = financeSource(finance, grants);
    if (percChange !== null && Math.abs(percChange) >= 20 && grantSources.length) {
      alerts.push(make('grant-change-' + financialPeriod, 'finance-variance', 'Grant receipts changed year-on-year',
        money(actual) + ' in ' + finance.period + ' versus ' + money(prior) + ' in the equivalent prior period (' +
        duration.format(Math.abs(percChange)) + '%' + (percChange < 0 ? ' lower).' : ' higher).'),
        finance.period, 'Finance Department, Government of Tamil Nadu', grantSources,
        'Request a grant-head reconciliation including release dates and any revised figures.',
        {rule: 'Compared with the same fiscal period; absolute change ≥ 20%.', numericChangePercent: percChange}));
    }
    const missing = rows(finance.metrics).filter((item) =>
      ['salaries', 'subsidies'].includes(item.id) && item.actual == null && financeSource(finance, item).length);
    for (const item of missing) {
      alerts.push(make(item.id + '-compilation-' + financialPeriod, 'data-gap',
        item.label + ' · actual pending', 'The monthly source marks the newest month as under compilation.',
        finance.period, financeOffice, financeSource(finance, item), 'Check the next official release for the compiled actual.'));
    }
    const reviewed = db.context?.reviewed ?? finance.reviewed ?? '';
    for (const record of records.works) {
      const src = sources(record.sources);
      if (!src.length) continue;
      if (rows(record.gaps).length) {
        alerts.push(make('case-gap-' + record.id, 'case-gap', record.title + ' · evidence to request',
          record.gaps.join(' · '), record.period, record.responsibleOffice ?? null, src,
          'Request the listed records from the implementing office and reconcile them using the case or tender ID.',
          {recordId: record.id}));
      }
      for (const event of rows(record.events)) {
        if (normal(event.kind) !== 'scheduled' || !/\b(closes|deadline|due)\b/.test(normal(event.label)) ||
          typeof event.at !== 'string' || !reviewed || event.at.slice(0, 10) < reviewed ||
          !Number.isFinite(Date.parse(event.at))) continue;
        const matching = src.filter((item) => item.url === event.sourceUrl);
        alerts.push(make('published-window-' + record.id + '-' + event.at, 'published-window',
          record.title + ' · ' + event.label, 'The cited record schedules this milestone for ' +
          clock.format(new Date(event.at)) + ' IST. Check for corrigenda and an updated status.',
          record.period, event.office ?? record.responsibleOffice ?? null, matching.length ? matching : src,
          'Check the latest official notice before relying on the published schedule.',
          {recordId: record.id, scheduledAt: event.at, asOf: reviewed}));
      }
    }
    return alerts;
  }

  if (typeof module === 'object' && module.exports) module.exports = {ledgerAnswer, ledgerAlerts};
  else Object.assign(root, {ledgerAnswer, ledgerAlerts});
})(globalThis);
