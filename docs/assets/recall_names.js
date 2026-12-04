(function (root) {
var AREA = { 'ELECTRICAL SYSTEM': 'electrical', 'POWER TRAIN': 'transmission & drivetrain', 'SERVICE BRAKES': 'brakes', 'VEHICLE SPEED CONTROL': 'speed control',
'FUEL/PROPULSION SYSTEM': 'fuel or EV drive system', 'FORWARD COLLISION AVOIDANCE': 'automatic emergency braking', 'VISIBILITY/WIPER': 'windshield & wipers',
'VISIBILITY': 'visibility', 'AIR BAGS': 'airbags', 'STRUCTURE': 'body structure', 'EXTERIOR LIGHTING': 'lights', 'ELECTRONIC STABILITY CONTROL (ESC)': 'stability control',
'LANE DEPARTURE': 'lane assist', 'ENGINE AND ENGINE COOLING': 'engine', 'SEAT BELTS': 'seat belts' };
function area(comp) {
var top = String(comp || 'other').split(':')[0].trim();
return (AREA[top] || top.toLowerCase()).replace('service brakes, hydraulic', 'brakes');
}
var PARTS = [
[/ANTILOCK|\bABS\b/, 'Anti-lock brakes'], [/PARKING BRAKE/, 'Parking brake'], [/BRAKE (HOSE|LINE|PIPE)/, 'Brake lines'], [/BRAKE/, 'Brakes'],
[/SPARE TIRE/, 'Spare tire'], [/\bTIRE/, 'Tires'], [/\bWHEEL/, 'Wheels'],
[/AIR ?BAG/, 'Airbags'], [/SEAT BELT|RESTRAINT/, 'Seat belts'], [/\bSEAT/, 'Seats'],
[/\bHOOD\b/, 'Hood'], [/\bDOOR/, 'Doors'], [/LIFTGATE|TAILGATE|TRUNK/, 'Tailgate or trunk'], [/WINDSHIELD|WINDOW|GLASS/, 'Glass'],
[/STEERING/, 'Steering'], [/SUSPENSION/, 'Suspension'], [/FUEL PUMP/, 'Fuel pump'], [/FUEL/, 'Fuel system'],
[/HEADLIGHT|HEADLAMP/, 'Headlights'], [/LIGHT|LAMP/, 'Lights'], [/WIPER/, 'Wipers'], [/CAMERA/, 'Rearview camera'],
[/TRANSMISSION|POWER TRAIN|DRIVESHAFT|AXLE/, 'Transmission & drivetrain'], [/ENGINE/, 'Engine'], [/BATTERY/, 'Battery'],
[/LABEL/, 'Labels'], [/ELECTRICAL|WIRING/, 'Electrical'], [/SPEED CONTROL|CRUISE/, 'Cruise control'],
];
function partName(comp, summary) {
if (/LABEL/i.test(comp || '') && /tire|placard|load|weight/i.test(summary || '')) return 'Tire and load label';
var segs = String(comp || '').toUpperCase().split(':').map(function (s) { return s.trim(); }).filter(Boolean).reverse();
for (var i = 0; i < segs.length; i++) for (var j = 0; j < PARTS.length; j++) if (PARTS[j][0].test(segs[i])) return PARTS[j][1];
var a = area(comp); return a.charAt(0).toUpperCase() + a.slice(1);
}
var clean = function (s) { return String(s || '').replace(/\s+/g, ' ').trim(); };
var OPENER = /^.*?\brecalling\b.*?\b(vehicles|trucks|pick-ups|pickups|cars|SUVs|equipment|tires|seats|motorcycles)\b(?:[^.]|\.(?=\d))*?(?<!\bCo)(?<!\bInc)\.(?!\d)\s*/i;
var SPLIT = /(?<!\bCo)(?<!\bInc)(?<!\bCorp)(?<!\bNo)\.\s+(?=[A-Z(])/;
function sentence(r) {
var s = clean(r.Summary).replace(OPENER, '');
var first = (s.split(SPLIT)[0] || '').trim().replace(/\.$/, '');
if (first.length < 25 || /recalling/i.test(first)) first = clean(r.Consequence).replace(/\.$/, '');
first = first ? first + '.' : '';
return first.length <= 220 ? first : first.slice(0, 220).replace(/\s+\S*$/, '').replace(/[,;:]$/, '') + '…';
}
var PLAIN = [[/requires the use of/gi, 'needs'], [/electronic control unit \(ECU\)|control unit\/module|control module/gi, 'computer'], [/\bmay malfunction\b/gi, 'may fail'],
[/\bmay not operate as designed\b/gi, 'may not work right'], [/occupant (sensing|classification) system/gi, 'passenger airbag sensor'], [/\bcomponent\b/gi, 'part'],
[/\bwithin\b/gi, 'in'], [/adhesive attaching/gi, 'glue holding'], [/tire and loading information placard/gi, 'tire label'], [/\s*\bon each vehicle\b/gi, ''],
[/\bcontains inaccurate\b/gi, 'shows the wrong'], [/\b(list|show)s? incorrect\b/gi, 'show the wrong'], [/\binoperative\b/gi, 'stop working'], [/\band\/or\b/gi, 'or'],
[/\binformation\b/gi, 'info'], [/\bair bag/gi, 'airbag'], [/\bexperience an increased resistance\b/gi, 'develop high resistance'], [/\bthe vehicle\b/gi, 'the car'], [/\bto attach it to the car\b/gi, '']];
var BAD = /\b(may|can|could|might|fail|fails|failed|not|incorrect|inaccurate|missing|without|detach|break|crack|leak|loose)\b/i;
function what(r) {
var parts = clean(r.Summary).replace(OPENER, '').split(SPLIT).map(clean).filter(Boolean);
if (parts.length && parts.join(' ') === parts.join(' ').toUpperCase()) parts = parts.map(function (x) { return x.toLowerCase(); });
var i = -1;
parts.some(function (x, k) { if (BAD.test(x) && !/recalling|comply with|federal motor vehicle safety standard/i.test(x)) { i = k; return true; } });
if (i > 0 && /^(these|this|they|it)\b/i.test(parts[i])) i -= 1;
var cq = clean(r.Consequence); if (cq === cq.toUpperCase()) cq = cq.toLowerCase();
var t = i >= 0 ? parts[i] : (cq.split(/\.\s+/)[0] || parts[0] || '');
t = t.replace(/^(in|on) (the )?(affected|these|some|certain|subject) (vehicles|trucks|cars|models)[^,]*,\s*/i, '')
.replace(/^(during|while|without) [^,]{0,120},\s*/i, '')
.replace(/^(as such|thus|therefore|additionally),\s*/i, '')
.replace(/^the (affected )?(vehicles|trucks|cars) (may )?/i, function (m, a, b, may) { return may ? 'may ' : ''; })
.split(/,?\s+(?:allowing|resulting in|which|causing|increasing|potentially|possibly|and could|that could|so the)\b|;/i)[0]
.replace(/\.$/, '').trim();
PLAIN.forEach(function (w) { t = t.replace(w[0], w[1]); });
t = t.replace(/\s+/g, ' ').trim(); t = t.charAt(0).toUpperCase() + t.slice(1);
return t.length <= 100 ? t : t.slice(0, 98).replace(/\s+\S*$/, '').replace(/[,;:]$/, '') + '…';
}
function recallName(r) { return { name: partName(r.Component, r.Summary), what: what(r), area: area(r.Component), sentence: sentence(r) }; }
if (typeof module !== 'undefined' && module.exports) module.exports = { recallName: recallName, area: area, sentence: sentence };
else root.recallName = recallName;
})(this);
