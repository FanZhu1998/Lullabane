// Every word in the game.
export const MOVES = [
  {
    id: 'garden',
    n: 'First Movement',
    t: 'The Weeping Garden',
    key: 'D',
    voice: 'Strings',
    got: 'The first voice comes back',
    ability: 'The last cut of a full phrase now throws a wave of sound.',
    music: 'garden',
    boss: 'boss1',
  },
  {
    id: 'house',
    n: 'Second Movement',
    t: 'The House Unwound',
    key: 'G',
    voice: 'Bells',
    got: 'The second voice comes back',
    ability: 'Three moths now fly at once, and they come home sooner.',
    music: 'house',
    boss: 'boss2',
  },
  {
    id: 'choir',
    n: 'Third Movement',
    t: 'The Drowned Choir',
    key: 'A',
    voice: 'Choir',
    got: 'The third voice comes back',
    ability: '',
    music: 'choir',
    boss: 'boss3',
  },
];
export const PROLOGUE = [
  'The winter Wren went quiet, the house of Marrow stopped its clocks and forbade all music.',
  'I kept one thing back: her music box. One tooth of its comb was broken, so the lullaby never reached its last note.',
  'On the longest night I wound it anyway. It played downward, and I went with it.',
];
export const PAGES = {
  garden: [
    'Otti says the garden sulks if nobody sings to it. So I sing to it. The roses lean in to hear.',
    'The doctor said noise would hurt me. Everyone agreed so quickly.',
    'They have stopped the clocks. Now nobody knows how long I have been lying here, not even me.',
  ],
  house: [
    'A lady comes to sit with me now. She is very soft and she has no feet. She says hush, and things do.',
    'I asked Otti to play the box. She said tomorrow. She looked at the door when she said it.',
    'Nobody in this house will say the word. I said it to the wallpaper. The wallpaper was very kind about it.',
  ],
  choir: [
    'If I have to go, I should like it to be loud.',
    'I broke the tooth off myself. Otti must keep it. Then the song cannot finish without her.',
    'Tell her I was not asleep all those nights. I was listening for her on the stairs.',
  ],
};
export const LINES = {
  start: ['Ottilie', 'So this is where the quiet comes from.'],
  wicks: ['Ottilie', 'Candles with teeth. Of course.'],
  raven: ['Ottilie', 'Those are our song books.'],
  bells: ['Ottilie', 'Four bells. Wren only ever hummed me four notes.'],
  bellok: ['Ottilie', 'There. You always were flat on the third.'],
  boss1: ['Ottilie', 'He used to do our hedges.'],
  house: ['Ottilie', 'Home. Taken apart, and put back by someone who hated it.'],
  keys: ['Ottilie', 'Her practice piece. She never did get past the middle.'],
  dancer: ['Ottilie', 'Wait for her to get dizzy. Everyone does.'],
  boss2: ['Ottilie', 'I am twenty-two, madam. I may slouch.'],
  choir: ['Ottilie', 'I know this tune. I have been walking on it.'],
  chorister: ['Ottilie', 'All that breath, and not one word.'],
  boss3: ['Ottilie', 'You were never the illness. You were only what we did about it.'],
};
export const AFTER = {
  garden: ['The strings go home into the music box. It sounds less like a box now, and more like a room with someone in it.'],
  house: ['The bells go home. For a moment every stopped clock in the house of Marrow clears its throat.'],
};
export const FINALE = [
  'She came apart into moths, and the moths went looking for windows.',
  'The box lay open on the altar with one gap in its comb. I had been carrying what fitted it.',
  'I had thought: while it is unfinished, she is not gone. So I never let anyone finish it.',
  'A lullaby is only kind if it ends.',
];
export const LASTLINE = 'Goodnight, Wren.';
export const HINT = {
  move: ['Drag on the left to walk', 'Walk with <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>'],
  atk: ['Tap the blade to cut. Keep tapping for a full phrase.', 'Click or <kbd>J</kbd> to cut. Keep going for a full phrase.'],
  jump: ['Jump, and jump again in the air', '<kbd>Space</kbd> to jump, and again in the air'],
  glide: ['Hold jump while falling to open your wings', 'Hold <kbd>Space</kbd> while falling to open your wings'],
  dodge: [
    'Red ground is about to hurt. Dodge at the last moment and time will hold its breath.',
    'Red ground is about to hurt. <kbd>Shift</kbd> at the last moment and time will hold its breath.',
  ],
  rip: ['The note is holding. Cut back now.', 'The note is holding. Cut back now.'],
  dash: ['Cut straight out of a dodge to run someone through', 'Cut straight out of a dodge to run someone through'],
  moth: ['Send moths after what you cannot reach', '<kbd>K</kbd> or right click sends moths after what you cannot reach'],
  req: ['The key is wound. Turn it.', 'The key is wound. <kbd>Q</kbd> to turn it.'],
  bells: ['Listen, then strike the bells in the same order', 'Listen, then strike the bells in the same order'],
  ring: ['Jump over the rings', 'Jump over the rings'],
};
export const CREDITS = [
  [
    'Music',
    'Composed for this game and rendered from recorded instruments: Versilian Studios Chamber Orchestra 2 Community Edition and VCSL (CC0), and Sonatina Symphonic Orchestra by Mattias Westlund (CC Sampling Plus 1.0).',
  ],
  [
    'Ottilie’s head',
    '“Isabelle” by David Marín, under the Creative Commons Attribution 4.0 licence. For this game it was set on her shoulders, its hair was dyed, its pointed ears were changed for human ones, and it was made lighter and given joints so that she can blink and her hair can swing.',
    [
      ['The original', 'https://sketchfab.com/3d-models/isabelle-58e7fb2bc54846d2bc5a44763f511adf'],
      ['The artist', 'https://sketchfab.com/louten'],
      ['The licence', 'https://creativecommons.org/licenses/by/4.0/'],
    ],
  ],
  ['Figures', 'Sculpted from the MakeHuman base mesh (CC0). Everything else in the Hush was built for this game.'],
  ['Letters', 'Grenze Gotisch by Omnibus-Type and the Fell Types digitised by Igino Marini, both under the SIL Open Font License.'],
  ['Engine', 'three.js, MIT License.'],
];
