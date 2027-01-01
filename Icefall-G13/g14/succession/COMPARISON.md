# What the archived clocks can tell us

This [additional audit](AGES.md) compares like processes where possible. It
uses no mapped reference as a vegetation input. The [V1 results](RESULTS.md)
give the island measurements. All photographs below were inspected directly.
The linked originals remain at their sources.

## From open sediment to forest

[Wardle (1974)](https://newzealandecology.org/nzje/2727) observed natural
succession on South Westland alluvium. Abandoned channels can develop a mixed
herb and sedge phase, then shrub thickets, then young forest. Mature forest
occupied deposits under a millennium old. [Wardle (1980)](https://doi.org/10.1080/0028825X.1980.10426921)
also describes diverging outcomes on gravel, fine sediment, poorly drained
peat and iron-cemented substrates. Repeated silting can renew fertile ground.
Natural swamps can contain abundant woody cover. V1 has different recruitment
rates and a nurse-shrub advantage, but lacks soil textural evolution,
specialized swamp trees, fertility renewal and organic soil accumulation.
A small wetland fraction alongside abundant scrub cannot identify the
amount of real wetland.

[Duncan's flood cohorts, summarized by Stewart, p. 19](https://www.doc.govt.nz/globalassets/documents/science-and-technical/dsis66.pdf#page=19),
included trees 475–500 years old. Shrubs attracting birds can extend the
initial kahikatea recruitment interval past a century. Floodplain microsites
for rimu include raised debris. [Wells and colleagues](https://doi.org/10.1080/03014223.1998.9517569)
recovered two broad periods of regional establishment in six centuries.
These dates are evidence for episodic disturbances, not a local flood return
period. V1 imposes annual background arrival with no lag for seed production
or animal dispersal, and each recorded burial only causes loss. It cannot
test the facilitation of forest renewal by freshly deposited silt.

The [Franz Josef sequence](https://doi.org/10.1111/nph.13226) is an
especially wet outwash comparison. Young sites below 15 years include turf
and scrub, evergreen forest species are present by 65 years, and tall-forest
biomass peaks on a much older surface around 5,000 years. Other observations
of [Westland glaciers](https://doi.org/10.1080/0028825X.1973.10430286)
indicate tall scrub within 30 years and young forest within 100 years on
favorable low, fine substrates. In an isolated V1 benign cell grass reaches
66.1% in year 5, shrubs 51.6% in year 30, and trees 64.8% in year 100.
The broad order is plausible. No field series cited here measures those
percentages. In V1 even the first year has positive nominal forest fraction,
and 600 years on fixed substrate approaches an equilibrium. Pioneer mats,
the time between germination and seed-bearing canopy and late retrogression
are missing. The favorable synthetic plot cannot establish which real
surfaces sustain open grass.

## Gravel and flood recurrence

[Meurk & Williams (1989), pp. 7–8](https://digitallibrary.landcareresearch.co.nz/digital/api/collection/p20022coll13/id/646/download#page=8)
summarize Canterbury braidplain stages. Early gravel pioneers and bar
consolidation may be separated from later shrub and grass mosaics by years
to decades. The authors explicitly describe their stages' ages as
hypothetical. Management, introduced species and the drier eastern climate
further limit transfer. A colonizable deposit is not necessarily a grassland.

[Hicks et al., fig. 1](https://iahs.info/uploads/dms/12453.49-pp-373-380-Hicks-AS7-.pdf#page=2)
shows pale broad bars interleaved with numerous shifting dark channels
between vegetated margins at Crossbank. The surveyed reach is about 4 km
long and its active bed about 1 km wide, at mean flow 120 m³/s and reported
median bed grain 28 mm. [Repeat surveys](https://doi.org/10.1016/S0928-2025(07)11143-3)
show substantial bed reworking inside five years on the Waimakariri.
[Gray & Harding](https://www.doc.govt.nz/globalassets/documents/science-and-technical/sfc279entire.pdf#page=14)
summarize the evidence using absolute vertical change over 0.2 m and
describe much longer turnover in other settings. Neither the channel scale
nor the return intervals match these small islands. The contrast concerns
the ordering of river adjustment and plant establishment, not the
percentage of an island expected to be bare.

The simulator's 400-year late geological cadence cannot sample these annual
surfaces. A weighted exposure duty from two representative flood stages,
one cumulative deposit thickness and one last substantial burial time cannot
recover an event count, lateral mobility or the duration for which a bar
has remained gravel. The old label 'gravel plain and fan' starts from thick
sediment, low slope and a wetland cutoff, with other kinds taking precedence.
[The code](../../engine/kinds.py) does not test the local bed grain,
provenance or repeated scour. Sites with recorded overbank deposition and
at least one day of flood duty become class 6 in preference to class 8
under the same low-wetland condition. The absence of this duty in the
gravel class therefore follows directly from the classification whenever
there is a deposit record. S1 also assigns its maximum 165 mm storage
to loose cover 1 m thick or deeper. Thick permeable gravel and moist fine
sediment can therefore have identical rooting storage. No count of that
legacy class should be read as bare gravel, or a bare fraction as proof of a
braidplain. The relevant missing history is the time since actual transport,
deposition, channel abandonment or repeated erosion on each substrate.

## Age of roots, trees and stands

[Marden et al. (2005)](https://icm.landcareresearch.co.nz/knowledgebase/publications/public/Mardenetal2005_Plant_and_Soil.pdf)
followed 12 indigenous riparian species. At five years, roots were mostly
within the upper 31 cm in this trial, with typical maximum spread diameters
of about 1–2.5 m. [The native forest species trial](https://doi.org/10.1186/s40490-018-0113-y)
also identifies structural differences, high water tables and stoniness
as constraints. These are young planted trees outside South Westland,
useful for development scales but not turnover measurements. V1 applies
one root profile per guild immediately, including to new recruits. On a
metre of substrate, a substantial fraction of the modeled woody profile is
already below 31 cm. Estimate this from the recorded cumulative profiles,
not by treating a mature tree rooting profile as a measured juvenile depth.

[Holdaway et al. (2011)](https://doi.org/10.1111/j.1365-2745.2011.01821.x)
sampled root traits along Franz Josef's age and nutrient gradients. Those
traits and species changes do not provide local fine-root survival curves.
[Direct growth-ring ages in other temperate and cold forests](https://doi.org/10.1038/s41467-018-05460-6)
vary from under a year to 12 years on average across samples. Chronological
age, carbon age and root turnover are different quantities. V1 has no
explicit root birth, death, regrowth or root reinforcement history. The
20–300 year scales describe expected patch turnover under the background
loss hazard only. They have no validation as root lifetimes.

For scale only, [Gill & Jackson (2000)](https://jacksonlab.stanford.edu/publications/belowground-ecology-roots-microbes-and-soils/global-patterns-root-turnover-terrestrial)
reviewed 190 studies worldwide. Their annual turnover averaged 10% for
whole tree root systems and 56% for forest fine roots, with 53% and 55%
for grassland and wetland fine roots. Birth and mortality can differ
strongly by season and measurement method. A [measurement guide](https://doi.org/10.1111/nph.17572)
describes this distinction. No directly comparable field turnover series on
the native lowland chronosequences was identified here. Applying global
means, exotic pine yield or grazed pasture rates to new indigenous recruits
would add unsupported precision.

[June (1982), table 32](https://ir.canterbury.ac.nz/server/api/core/bitstreams/1ac8b923-fd95-4937-bd1b-372e0445f08b/content#page=167)
reported three canopy rimu deaths among 158 individuals over 2.3 years
in two North Westland stands, about 0.8% annually. An alternative census
estimate was 0.2–0.4% annually. V1's annual background forest hazard alone
is 1/300. Wind and wetness can make the complete loss rate much higher.
Comparing the model's canopy area with this sparse, species-specific stem
data can flag a scale problem. It cannot validate the gust response or
establish that a multi-species site should take 300 years to close.

## Landscape observations

* [South Westland floodplain aerial, p. 16](https://www.kwwg.org.nz/wp-content/uploads/2025/06/Kaihikatea-Tree.pdf#page=16)
  shows a sinuous watercourse and irregular lines of tall trees on slightly
  higher ground inside a broad wet mosaic. Pale clearings in such a photograph
  do not imply dry grass.
* [Waitaha and Waiho photographs, p. 11](https://qeiinationaltrust.org.nz/wp-content/uploads/2018/02/Open_Space_72.pdf#page=11)
  show low mixed vegetation, shrubs and scattered emergent trees, including
  forest beside a sphagnum–fern fen. Historical use and management mean
  these are structural examples only.
* [New Zealand wetland photographs, figs. 59–62](https://www.doc.govt.nz/documents/science-and-technical/WetlandsBWc.pdf#page=10)
  include western Southland tussock bog with shrub patches and a separate
  lowland fern bog. The Canterbury comparison shows a darker saturated
  trough in a broad tussock-covered slope. Different plants with similar
  stature can form apparently continuous open cover.
