// Everything the journal can record. Tiers set how often a thing turns up:
// common most walks, uncommon every few, rare a handful of times in fifty
// walks, legendary perhaps once in a hundred.
export const CATALOG = [
  // Wildlife
  {id: 'flock-flush', kind: 'animal', tier: 'common', name: 'A flock lifting from the trees', note: 'Finches and tits scatter at a footstep.', hint: 'Small birds in the crowns'},
  {id: 'starlings', kind: 'animal', tier: 'uncommon', name: 'Starlings in the meadow', note: 'A dark, chattering cloud rises from the grass.', hint: 'A flock in open grass'},
  {id: 'squirrel', kind: 'animal', tier: 'common', name: 'Red squirrel', note: 'Gone up the trunk in a spiral.', hint: 'Something quick among the trunks'},
  {id: 'hare', kind: 'animal', tier: 'uncommon', name: 'Brown hare', note: 'Long ears, and a zig-zag dash.', hint: 'Out in the open fields'},
  {id: 'roe-deer', kind: 'animal', tier: 'uncommon', name: 'Roe deer', note: 'Grazing at the edge of the trees.', hint: 'At the woodland edge, early or late'},
  {id: 'fox', kind: 'animal', tier: 'rare', name: 'Fox', note: 'Trotting its own way in the half-light.', hint: 'Abroad at dusk'},
  {id: 'red-deer-stag', kind: 'animal', tier: 'legendary', name: 'Red deer stag', note: 'Antlers like branches against the sky.'},
  {id: 'ducks', kind: 'animal', tier: 'uncommon', name: 'Mallards on the water', note: 'They flew off quacking.', hint: 'On a pond'},
  {id: 'heron', kind: 'animal', tier: 'rare', name: 'Grey heron', note: 'Still as a post at the water’s edge.', hint: 'Patient, by still water'},
  {id: 'buzzard', kind: 'animal', tier: 'uncommon', name: 'Buzzard circling', note: 'Riding the warm air, mewing.', hint: 'High over open ground'},
  {id: 'woodpecker', kind: 'animal', tier: 'common', name: 'Woodpecker drumming', note: 'Heard, not seen.', hint: 'A sound in old woods'},
  {id: 'cuckoo', kind: 'animal', tier: 'uncommon', name: 'Cuckoo', note: 'Heard calling across the valley.', hint: 'A spring voice'},
  {id: 'owl-call', kind: 'animal', tier: 'uncommon', name: 'Tawny owl', note: 'A hoot in the dark.', hint: 'After nightfall'},
  {id: 'fish-rise', kind: 'animal', tier: 'common', name: 'A fish rising', note: 'Rings spreading on the water.', hint: 'Watch still water'},
  {id: 'dragonfly', kind: 'animal', tier: 'uncommon', name: 'Dragonfly', note: 'Hovering, then gone in a blink.', hint: 'Over water in summer'},
  {id: 'butterfly-white', kind: 'animal', tier: 'common', name: 'Small white butterfly', note: 'Wavering over the grass.'},
  {id: 'butterfly-brimstone', kind: 'animal', tier: 'common', name: 'Brimstone butterfly', note: 'The colour of butter.', hint: 'A pale yellow flutter'},
  {id: 'butterfly-peacock', kind: 'animal', tier: 'common', name: 'Peacock butterfly', note: 'Four eyes on its wings.', hint: 'A dark red flutter'},
  {id: 'butterfly-orange-tip', kind: 'animal', tier: 'uncommon', name: 'Orange-tip butterfly', note: 'A spring-only visitor.', hint: 'In spring'},
  {id: 'butterfly-blue', kind: 'animal', tier: 'uncommon', name: 'Common blue butterfly', note: 'A scrap of summer sky.', hint: 'In summer meadows'},
  {id: 'butterfly-red-admiral', kind: 'animal', tier: 'uncommon', name: 'Red admiral', note: 'Black and scarlet, late in the year.', hint: 'Late summer and autumn'},
  {id: 'butterfly-swallowtail', kind: 'animal', tier: 'legendary', name: 'Swallowtail', note: 'Yellow and black, and very rare.'},
  {id: 'fireflies', kind: 'animal', tier: 'rare', name: 'Glow-worms and fireflies', note: 'Small green lights over the grass.', hint: 'Warm summer nights'},

  // Places
  {id: 'pond', kind: 'place', tier: 'common', name: 'A woodland pond', note: 'Still water and a sky in it.', hint: 'Where water gathers'},
  {id: 'lake', kind: 'place', tier: 'rare', name: 'A hidden lake', note: 'Wide water among the hills.', hint: 'Follow a big brook down'},
  {id: 'cascade', kind: 'place', tier: 'uncommon', name: 'A tumbling cascade', note: 'Water falling over stone.', hint: 'Where a brook drops'},
  {id: 'gorge', kind: 'place', tier: 'rare', name: 'A gorge', note: 'The brook has cut deep into the hill.', hint: 'A brook in a deep cut'},
  {id: 'cliff', kind: 'place', tier: 'uncommon', name: 'An escarpment', note: 'A long wall of rock.', hint: 'Where the land breaks'},
  {id: 'great-cliff', kind: 'place', tier: 'rare', name: 'A great cliff', note: 'A sheer face taller than the trees.', hint: 'A very high rock face'},
  {id: 'tor', kind: 'place', tier: 'uncommon', name: 'A granite tor', note: 'Stacked stone on the hilltop.', hint: 'Rock on a high place'},
  {id: 'boulder-field', kind: 'place', tier: 'common', name: 'A field of boulders', note: 'Mossy stones left by old ice.', hint: 'Scattered stones'},
  {id: 'stone-wall', kind: 'place', tier: 'common', name: 'An old stone wall', note: 'Someone built this, long ago.', hint: 'Signs of old fields'},
  {id: 'giant-log', kind: 'place', tier: 'uncommon', name: 'A fallen giant', note: 'A great trunk across the brook.', hint: 'A crossing'},
  {id: 'birch-glade', kind: 'place', tier: 'common', name: 'A birch glade', note: 'White trunks in soft light.', hint: 'Pale trunks'},
  {id: 'ancient-tree', kind: 'place', tier: 'rare', name: 'An ancient oak', note: 'Centuries old, standing alone.', hint: 'One very old tree'},
  {id: 'fairy-ring', kind: 'place', tier: 'rare', name: 'A fairy ring', note: 'Mushrooms in a perfect circle.', hint: 'A circle in the woods'},
  {id: 'standing-stones', kind: 'place', tier: 'legendary', name: 'Standing stones', note: 'A ring of old stones in the open.'},
  {id: 'hilltop', kind: 'place', tier: 'uncommon', name: 'A high viewpoint', note: 'The woods spread out below.', hint: 'Climb'},

  // Plants and fungi
  {id: 'wildflowers', kind: 'plant', tier: 'common', name: 'A wildflower meadow', note: 'Colour in the long grass.', hint: 'Open ground in spring or summer'},
  {id: 'autumn-woods', kind: 'plant', tier: 'common', name: 'Autumn colour', note: 'Gold and copper in the crowns.', hint: 'An autumn walk'},
  {id: 'blossom', kind: 'plant', tier: 'uncommon', name: 'Petals on the wind', note: 'Spring blossom drifting down.', hint: 'Spring, with a breeze'},
  {id: 'mushrooms', kind: 'plant', tier: 'common', name: 'Mushrooms', note: 'Pale caps in the leaf litter.', hint: 'Damp woods in autumn'},

  // Sky and weather
  {id: 'sunrise', kind: 'sky', tier: 'common', name: 'Sunrise', note: 'The first light through the trees.', hint: 'An early start'},
  {id: 'sunset', kind: 'sky', tier: 'common', name: 'Sunset', note: 'The day going gold, then grey.', hint: 'Stay out late'},
  {id: 'starry-night', kind: 'sky', tier: 'uncommon', name: 'A starry night', note: 'The whole sky out above the trees.', hint: 'A clear night'},
  {id: 'full-moon', kind: 'sky', tier: 'rare', name: 'A full moon', note: 'Moonlight bright enough to cast shadows.', hint: 'A clear night, at the right time'},
  {id: 'morning-mist', kind: 'sky', tier: 'uncommon', name: 'Mist in the valley', note: 'The hollows filled with white.', hint: 'A cool early morning'},
  {id: 'rain-shower', kind: 'sky', tier: 'common', name: 'A rain shower', note: 'The woods hiss and drip.', hint: 'Wait for weather'},
  {id: 'snowfall', kind: 'sky', tier: 'uncommon', name: 'Falling snow', note: 'The world gone quiet.', hint: 'A winter walk'},
  {id: 'rainbow', kind: 'sky', tier: 'rare', name: 'A rainbow', note: 'After the rain, with the sun behind you.', hint: 'After rain, sun at your back'},
  {id: 'thunder', kind: 'sky', tier: 'rare', name: 'Distant thunder', note: 'A rumble rolling round the hills.', hint: 'A heavy rain'},
  {id: 'meteor', kind: 'sky', tier: 'legendary', name: 'A shooting star', note: 'There, and gone.'},
];

export const CATALOG_BY_ID = Object.fromEntries(CATALOG.map(c => [c.id, c]));
