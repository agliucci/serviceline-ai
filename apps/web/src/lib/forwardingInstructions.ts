export type AnswerMode = 'every_call' | 'missed_busy' | 'after_hours';
export type PhoneProvider =
  | 'iphone'
  | 'android'
  | 'verizon'
  | 'att'
  | 'tmobile'
  | 'comcast'
  | 'ringcentral'
  | 'other';

export const ANSWER_MODES: { id: AnswerMode; label: string; recommended?: boolean; blurb: string }[] = [
  {
    id: 'missed_busy',
    label: 'Only when you don’t answer',
    recommended: true,
    blurb: 'Best for most HVAC shops. Your phones ring first; ServiceLine picks up missed or busy calls.'
  },
  {
    id: 'every_call',
    label: 'Every call',
    blurb: 'Always forward. The AI answers first — staff phones may not ring unless you transfer.'
  },
  {
    id: 'after_hours',
    label: 'After hours only',
    blurb: 'Use your carrier or phone system schedule so daytime calls stay with your team.'
  }
];

export const PHONE_PROVIDERS: { id: PhoneProvider; label: string }[] = [
  { id: 'iphone', label: 'iPhone' },
  { id: 'android', label: 'Android' },
  { id: 'verizon', label: 'Verizon' },
  { id: 'att', label: 'AT&T' },
  { id: 'tmobile', label: 'T-Mobile' },
  { id: 'comcast', label: 'Comcast Business' },
  { id: 'ringcentral', label: 'RingCentral' },
  { id: 'other', label: 'Other / desk phone / PBX' }
];

function digitsOnly(e164: string): string {
  return e164.replace(/\D/g, '');
}

/** Star-code style destinations often want 10-digit US. */
function tenDigit(e164: string): string {
  const d = digitsOnly(e164);
  if (d.length === 11 && d.startsWith('1')) return d.slice(1);
  return d;
}

export function forwardingSteps(
  mode: AnswerMode,
  provider: PhoneProvider | '',
  servicelineE164: string
): { title: string; steps: string[]; note?: string } {
  const dest = tenDigit(servicelineE164) || servicelineE164;
  const pretty = servicelineE164;

  if (!provider) {
    return {
      title: 'Choose your phone or carrier',
      steps: ['Select how you receive business calls so we can show the right forwarding steps.']
    };
  }

  if (mode === 'after_hours') {
    return {
      title: 'After-hours routing',
      steps: [
        `Keep your existing business number. Do not use unconditional Always Forward for daytime calls.`,
        `In your phone system or carrier account, add a schedule (nights/weekends) that forwards to ${pretty}.`,
        `RingCentral, Comcast Business, and most PBXs: create a time-based rule → forward to ${dest}.`,
        `Mobile-only shops: use the carrier app’s “conditional” or schedule features if available; otherwise use No Answer forwarding and silence phones after hours.`
      ],
      note: 'Exact menus vary by plan. If you get stuck, send us a screenshot of your carrier’s call settings.'
    };
  }

  const conditional =
    mode === 'missed_busy'
      ? {
          goal: 'Forward only when busy or unanswered (not every call)',
          verizon: `Dial *71 + ${dest} (or use Verizon call forwarding → Busy / No Answer → ${pretty}).`,
          att: `Use AT&T Conditional Call Forwarding: busy *67 + ${dest}, no-answer *61 + ${dest} (or MyAT&T app).`,
          tmobile: `In T-Mobile: Phone settings → Call forwarding → turn on Busy and Not reachable / No answer to ${pretty}.`,
          starBusy: `Busy: *67${dest}# then Call. No answer: *61${dest}# then Call (common GSM; confirm with your carrier).`,
          alwaysWarn: ''
        }
      : {
          goal: 'Forward every call to ServiceLine (Always Forward)',
          verizon: `Verizon: *72 + ${dest} or Call forwarding → Forward all calls → ${pretty}.`,
          att: `AT&T: *21*${dest}# or MyAT&T → Call forwarding → All calls → ${pretty}.`,
          tmobile: `T-Mobile: *72${dest} or Call forwarding → Always forward → ${pretty}.`,
          starBusy: `Common Always Forward: *72${dest} or *21*${dest}# — confirm with your carrier.`,
          alwaysWarn: 'Staff desk phones may not ring while Always Forward is on.'
        };

  const byProvider: Record<PhoneProvider, string[]> = {
    iphone: [
      conditional.goal,
      'On iPhone: Settings → Phone → Call Forwarding (this is usually Always Forward only).',
      mode === 'missed_busy'
        ? `For missed/busy only, use your carrier codes or carrier app instead of the iOS Call Forwarding toggle. ${conditional.starBusy}`
        : `Turn on Call Forwarding and enter ${pretty}.`,
      conditional.alwaysWarn
    ].filter(Boolean),
    android: [
      conditional.goal,
      'Open Phone app → ⋮ → Settings → Calls → Call forwarding (wording varies by phone).',
      mode === 'missed_busy'
        ? `Enable When busy and When unanswered to ${pretty}. Leave Always forward off.`
        : `Enable Always forward to ${pretty}.`,
      conditional.alwaysWarn
    ].filter(Boolean),
    verizon: [conditional.goal, conditional.verizon, conditional.alwaysWarn].filter(Boolean),
    att: [conditional.goal, conditional.att, conditional.alwaysWarn].filter(Boolean),
    tmobile: [conditional.goal, conditional.tmobile, conditional.alwaysWarn].filter(Boolean),
    comcast: [
      conditional.goal,
      `Sign in to Comcast Business Voice / VoiceEdge → Call forwarding.`,
      mode === 'missed_busy'
        ? `Set Busy and No Answer destinations to ${pretty}. Leave Immediate/Always off for daytime.`
        : `Set Immediate / Always forward to ${pretty}.`,
      conditional.alwaysWarn
    ].filter(Boolean),
    ringcentral: [
      conditional.goal,
      'RingCentral Admin → Phone System → Auto-Receptionist or Users → Call handling.',
      mode === 'missed_busy'
        ? `Send unanswered/busy to external number ${pretty} (or a rule that dials ${dest}).`
        : `Route inbound directly to external number ${pretty}.`,
      'For after-hours schedules, use Business Hours rules instead of Always Forward.'
    ],
    other: [
      conditional.goal,
      `In your PBX or carrier portal, forward to ${pretty} (${dest}).`,
      mode === 'missed_busy'
        ? 'Prefer Busy + No Answer (conditional). Avoid unconditional Always Forward unless you want AI first.'
        : 'Use unconditional / Always Forward to the ServiceLine number.',
      conditional.alwaysWarn
    ].filter(Boolean)
  };

  return {
    title: 'Forwarding steps',
    steps: byProvider[provider],
    note: 'Your customers keep dialing your existing business number. You forward that line to ServiceLine.'
  };
}
