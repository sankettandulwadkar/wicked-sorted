/** English labels: the source the Spanish and Portuguese files follow. */
import type { Verdict } from '../api/types';

export const en = {
  locale: 'en-US',
  // App
  settings: 'Settings',
  offlineSaved: (when: string, town: string) =>
    `You're offline. These are your last results, from ${when} (${town}).`,
  photoUnreadable: "We couldn't read that photo.",
  offline: "You're offline. Try again when you have a connection.",
  somethingWrong: 'Something went wrong. Please try again.',
  // Scan
  change: 'Change',
  offlineScan:
    "You're offline. Scans and searches will work again once you have a connection.",
  seeLastResults: 'See my last results',
  headline: 'What needs a new home?',
  takePhoto: 'Take a photo',
  choosePhoto: 'Choose from photos',
  orType: 'Or type an item',
  typePlaceholder: 'e.g. jacket, TV, pizza box',
  check: 'Check',
  sorting: 'Sorting…',
  // Town picker
  pickTown: 'Pick your town',
  townIntro: "We use your town's rules. It's saved on this phone only.",
  findingTown: 'Finding your town…',
  useMyLocation: 'Use my location',
  locationStays: 'Your location is checked on this phone and never sent.',
  outsidePilot: 'You’re outside our pilot towns. Type your town below.',
  noLocationPick: 'We couldn’t get your location. Pick your town instead.',
  townLines: {
    Boston: 'Weekly curbside · Zero Waste Days',
    Cambridge: 'Weekly curbside · compost carts',
    Milton: 'Weekly curbside, same day as trash',
    Somerville: 'Weekly curbside · Zero-Sort',
    Weston: 'Transfer Station · no curbside',
  } as Record<string, string>,
  anotherTown: 'Another Massachusetts town',
  townPlaceholder: 'e.g. Arlington',
  use: 'Use',
  // Settings
  back: '← Back',
  town: 'Town',
  pickupReminders: 'Pickup reminders',
  language: 'Language',
  sameAsPhone: (name: string) => `Same as my phone (${name})`,
  savedOnPhone: 'Saved on this phone',
  savedExplainer:
    'Your town, pickup day and last results are saved on this phone only, so they still show when you have no signal.',
  deleteSaved: 'Delete my saved results',
  noSaved: 'No saved results.',
  ourData: 'Our data',
  aboutData: 'About our data',
  privacyPolicy: 'Privacy policy',
  // Confirm
  retake: '← Retake photo',
  isThisEverything: 'Is this everything?',
  fixHint: "Tap a name to fix it, or remove what isn't there.",
  noneFoundAdd: "We didn't find any items. Add one below.",
  itemName: (n: number) => `Item ${n} name`,
  remove: (name: string) => `Remove ${name}`,
  isClean: (name: string) => `Is ${name} clean?`,
  clean: 'Clean',
  greasy: 'Greasy',
  addMissed: 'Add a missed item',
  addPlaceholder: 'e.g. pizza box',
  add: 'Add',
  sortCount: (n: number) => (n === 1 ? 'Sort 1 item' : `Sort ${n} items`),
  // Results
  yourResults: (n: number) => (n === 1 ? 'Your result' : `Your ${n} results`),
  scanAgain: '← Scan again',
  closestFirst: 'Closest first',
  finding: 'Finding…',
  tryAgain: 'Try again',
  useLocation: 'Use location',
  noLocationCheck: "We couldn't get your location. Check location access for this site.",
  notCovered:
    "Local details for your town aren't covered yet, so these are statewide answers.",
  noneFoundPhoto: "We didn't find any items. Try another photo.",
  rulesChecked: (date: string) => `Rules checked ${date}`,
  townRules: (town: string) => (town ? `${town}’s rules` : 'Town rules'),
  scanSomethingElse: 'Scan something else',
  // Result card
  verdicts: {
    donate: 'Donate',
    recycle: 'Recycle',
    special_dropoff: 'Drop-off',
    trash: 'Trash',
    not_sure: 'Not sure',
  } as Record<Verdict, string>,
  closestOf: (shown: number, total: number) => `The ${shown} closest of ${total} places.`,
  placesTakeThis: (total: number, button: string) =>
    `${total} places take this. Tap "${button}" to see the closest.`,
  safety: (tip: string) => `Safety: ${tip}`,
  yes: 'Yes',
  no: 'No',
  findDropOffSite: 'Find a drop-off site',
  directions: 'Directions',
  directionsTo: (name: string) => `Directions to ${name}`,
  call: 'Call',
  callPlace: (name: string, phone: string) => `Call ${name}, ${phone}`,
  /** The next-step buttons a place can have, by their English name. */
  actions: {
    'Find a bin': 'Find a bin',
    'Find a drop-off': 'Find a drop-off',
    'Book a pickup': 'Book a pickup',
    'Email photos first': 'Email photos first',
    'See dates': 'See dates',
  } as Record<string, string>,
  // How a typed word was read
  addedMissing: (item: string) =>
    `Thanks! We don't have a rule for ${item} yet, so we've added it to our list. Until then, check your town's rules below.`,
  typeDifferently: 'Try typing it a different way.',
  didYouMean: 'Did you mean',
  /** "We sorted <item> as <name>. Is that right?", split around the two names. */
  sortedAs: ['We sorted ', ' as ', '. Is that right?'] as [string, string, string],
  sortedAsLearned: ', as people like you taught us',
  isThatRight: 'Is that right?',
  thanksLearn: 'Thanks! That helps the app learn.',
  whichOfThese: 'Which of these is it?',
  // Was this right?
  wasThisRight: 'Was this right?',
  wasRight: (item: string) => `Yes, ${item} was right`,
  wasWrong: (item: string) => `No, ${item} was wrong`,
  reportedClosed: 'Reported closed or wrong by 2 people. Check before going.',
  thanksForLetting: 'Thanks for letting us know!',
  reportSent: "Thanks! We'll check it and fix it.",
  whatWasWrong: 'What was wrong?',
  reasons: {
    wrong_bin: 'Wrong place to put it',
    place_wrong: 'A place is closed or wrong',
    other: 'Something else',
  },
  whichPlace: 'Which place?',
  tellUsMore: 'Tell us more (optional)',
  notePlaceholder: 'Please leave out names, phone numbers and addresses.',
  sending: 'Sending…',
  sendReport: 'Send report',
  cancel: 'Cancel',
  sendFailed: "We couldn't send it. Please try again.",
  sell: {
    offer: 'Want to sell it instead?',
    intro: (item: string) =>
      `See what ${item} sold for nearby, then set your own price. We don't suggest one.`,
    sites: {
      ebay: 'eBay sold prices',
      facebook: 'Facebook Marketplace',
      craigslist: 'Craigslist',
    } as Record<string, string>,
    write: 'Write a listing for me',
    writing: 'Writing…',
    yourListing: 'Your listing',
    fillIn: 'Fill in the [brackets], add a photo and your price, then paste it.',
    copy: 'Copy listing',
    copied: 'Copied!',
  },
  // Pickup reminders
  needConnection: 'Pickup reminders need a connection.',
  noCurbside: (town: string) =>
    `${town} has no curbside pickup, so there are no pickup days to add.`,
  addressIntro:
    'Want a reminder the night before trash and recycling day? Enter your street address and we’ll find your pickup days.',
  streetAddress: 'Street address',
  addressPlaceholder: 'Street address, like 12 Elm St',
  addressesInSchedule: 'Addresses in the schedule',
  findMyDays: 'Find my pickup days',
  addressPrivacy: (town: string) =>
    `Your address is only used to look up your days in ${town}’s pickup schedule. We never save it, on this phone or on our servers. Only your pickup days are kept, on this phone.`,
  addressNotFound: (town: string, canPick: boolean) =>
    `We couldn't find that address in ${town}'s pickup schedule. Check the street number and name, or ${canPick ? 'pick your day below' : "use the city's own schedule below"}.`,
  /** "<place>: trash and recycling on <days>." */
  pickupsOn: ': trash and recycling on ',
  followLive: (town: string) => `Follow ${town}’s live schedule`,
  followLiveHint: (town: string) =>
    `Adds ${town}’s own schedule for your home to your calendar. It changes by itself for holiday and weather delays, but has no reminders.`,
  dayLate: (holiday: string) => `a day late for ${holiday}`,
  notRightDay: 'Not the right day? Pick yours:',
  orPickDay: 'Or pick the day your trash and recycling is picked up:',
  pickupDay: 'Pickup day',
  weekdaysShort: { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri' } as Record<
    string,
    string
  >,
  weekdays: {
    mon: 'Monday',
    tue: 'Tuesday',
    wed: 'Wednesday',
    thu: 'Thursday',
    fri: 'Friday',
    sat: 'Saturday',
  } as Record<string, string>,
  and: ' and ',
  addToCalendar: 'Add pickups to my calendar',
  calendarHint:
    'Adds the next 12 months, each with a reminder at 7 p.m. the night before, and moves pickups a day after holidays. For weather delays, use ',
  yourPickupDays: (days: string) => `Your pickup days: ${days}.`,
  openOfficial: (name: string) => `Open ${name}`,
  // About our data
  about: {
    sources:
      'Every answer comes from official rules: the Massachusetts Department of Environmental Protection (MassDEP) and your town’s own recycling pages. Each result shows the date we last checked your town’s rules, with a link to them.',
    howOften: 'How often we check',
    checks: [
      'Pickup schedules: every weekend.',
      'Recycling rules, drop-off sites, town details, donation lists and hours: on the 1st of each month.',
      'Items Massachusetts bans from the trash: every three months.',
      'Open now and closing times: live from Google when you look.',
    ],
    midMonth:
      'If your town changes a rule in the middle of the month, we may show the old rule until the 1st. For anything urgent, check your town’s website.',
    whatWeKeep: 'What we keep',
    keep: [
      'Photos are used once to name the items, then dropped. We never store them.',
      'Your town and last results stay on your phone.',
      'Your location, if you share it, never leaves your phone.',
      'Your address, if you use it to find your pickup days, is sent once to your town’s pickup schedule and never saved. Only your pickup days stay on your phone.',
      'A random ID made by the app counts your daily scans. We only keep a scrambled version of it, for a day.',
      'When you tell us how we read a word, we keep the word and the vote, never who voted.',
    ],
    readPrivacy: 'Read the full privacy policy',
    translated:
      'Card text in Spanish and Portuguese is translated by Claude, an AI model. If something reads oddly, tap 👎 and tell us.',
    osm: 'Town borders © OpenStreetMap contributors.',
  },
};

export type Strings = typeof en;
