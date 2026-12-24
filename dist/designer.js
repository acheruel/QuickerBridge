"use strict";
// v1.06 — section designer: draw any cross-section (plates, angles, polygons,
// holes, several materials) and read its properties (A, I, J, Cw, centroid,
// shear centre, plastic moduli...), computed by quickerbridge/drawn_section.py.
// The drawings are saved with the project (model.drawn_sections) and never
// change the analysis; "Add to the bridge" makes a girder ready for the S6
// resistance (I in plates, web and four angles) or else copies E and Ix.
Object.assign(words.fr,{dsTitle:'Section quelconque',dsSub:'Dessinez une section ou partez d’un exemple; les propriétés suivent à chaque modification. Dimensions en mm.',dsOpen:'Section quelconque',dsOpenSub:'Dessiner une section : I, J, Cw, centres, modules',
 dsSection:'Section',dsName:'Nom',dsNew:'Nouvelle section',dsRemoveSection:'Supprimer cette section',dsExamples:'Exemples prêts',dsExamplesHelp:'Un clic ouvre l’exemple dans une nouvelle section, dimensions modifiables.',dsAdd:'Ajouter une pièce',dsParts:'Pièces',dsPartsHelp:'La pièce du haut de la liste passe devant : là où deux pièces se superposent, c’est elle qui compte.',dsNoParts:'Aucune pièce.',
 dsEx_isym:'I symétrique',dsEx_imono:'I monosymétrique',dsEx_riveted:'Âme + 4 cornières',dsEx_composite:'I + dalle de béton',dsEx_box:'Caisson',dsEx_channel:'Profilé en C',dsEx_angle:'Cornière',dsEx_tee:'Té',dsEx_tube:'Tube rond',
 dsT_rect:'Plaque',dsT_circle:'Cercle plein',dsT_tube:'Tube rond',dsT_isection:'Poutre en I',dsT_tee:'Té',dsT_channel:'Profilé en C',dsT_angle:'Cornière',dsT_box:'Caisson',dsT_riveted:'Âme + 4 cornières',dsT_polygon:'Polygone',
 dsD_h:'Hauteur h',dsD_b:'Largeur b',dsD_d:'Diamètre extérieur d',dsD_t:'Épaisseur t',dsD_tw:'Épaisseur d’âme w',dsD_bt:'Semelle sup. b',dsD_tt:'Semelle sup. t',dsD_bb:'Semelle inf. b',dsD_tb:'Semelle inf. t',dsD_r:'Rayon de congé r',dsD_a:'Aile horizontale a',dsD_angle_b:'Aile verticale b',dsD_riveted_a:'Cornière, aile horiz.',dsD_riveted_b:'Cornière, aile vert.',dsD_riveted_t:'Cornière, épaisseur',dsD_hw:'Plaque d’âme, hauteur',dsD_riveted_tw:'Plaque d’âme, épaisseur',dsD_ot:'Cornières au-dessus de l’âme',dsD_ob:'Cornières sous l’âme',dsD_flange_b:'Largeur d’aile b',dsD_flange_t:'Épaisseur d’aile t',dsD_box_tw:'Âmes, épaisseur',
 dsX:'Position x',dsY:'Position y',dsRotation:'Rotation (°)',dsMirror:'Miroir',dsVoid:'Vide (trou)',dsMaterial:'Matériau',dsMat_steel:'Acier',dsMat_concrete:'Béton',dsMat_aluminium:'Aluminium',dsMat_custom:'Autre',dsE:'E (MPa)',dsNu:'Coefficient de Poisson ν',dsGamma:'Poids volumique (kN/m³)',dsPoints:'Sommets x ; y (un par ligne, collage depuis Excel accepté)',dsPointsBad:'Ligne illisible. Écrivez « x ; y », un sommet par ligne.',
 dsFront:'Avancer',dsBack:'Reculer',dsDuplicate:'Dupliquer',dsDelete:'Supprimer',dsExplode:'Séparer en pièces',dsPolygonize:'Convertir en polygone',dsFlip:'Copie symétrique',
 dsSelect:'Sélection',dsRectTool:'Plaque',dsCircleTool:'Cercle',dsPolyTool:'Polygone',dsVoidTool:'Dessiner un vide',dsGrid:'Grille',dsAuto:'auto',dsSnap:'Aimanter',dsFit:'Ajuster',dsZoomIn:'Agrandir',dsZoomOut:'Réduire',dsUndo:'Annuler (Ctrl Z)',dsRedo:'Rétablir (Ctrl Y)',dsMesh:'Maillage',
 dsHint_select:'Glissez une pièce pour la déplacer, le fond pour déplacer la vue; molette pour agrandir.',dsHint_rect:'Glissez d’un coin à l’autre de la plaque.',dsHint_circle:'Glissez du centre vers le bord.',dsHint_polygon:'Cliquez les sommets; fermez sur le premier point ou avec Entrée. Maj : horizontal ou vertical. Retour arrière : enlever le dernier.',
 dsStart:'Choisissez un exemple',dsStartSub:'ou dessinez directement avec les outils ci-dessus.',dsResults:'Propriétés',dsGeometry:'Géométrie',dsElastic:'Flexion élastique',dsPlastic:'Flexion plastique',dsTorsion:'Torsion et gauchissement',dsShear:'Cisaillement et asymétrie',
 dsR_A:'aire',dsR_Atr:'aire transformée',dsR_Ag:'aire réelle',dsR_w:'poids propre',dsR_per:'périmètre extérieur',dsR_xbar:'depuis la gauche',dsR_ybar:'depuis le bas',dsR_I1:'axe fort principal',dsR_I2:'axe faible principal',dsR_angle:'angle de l’axe 1',dsR_top:'fibre du haut',dsR_bottom:'fibre du bas',dsR_left:'fibre de gauche',dsR_right:'fibre de droite',dsR_pna:'ANP depuis le bas',dsR_J:'constante de torsion',dsR_Jloose:'pièces non liées',dsR_Cw:'gauchissement',dsR_C:'C',dsR_CG:'de G à C (centre de torsion)',dsR_Av:'aire de cisaillement',dsR_beta:'asymétrie, haut comprimé',dsR_betay:'asymétrie, droite comprimée',
 dsBuiltUp:'Pièces en contact : J suppose un lien continu entre elles. Pour un assemblage riveté ou boulonné, la valeur réelle se situe entre les deux J.',dsApart:'La section compte {n} parties qui ne se touchent pas : torsion et cisaillement non calculés. Rapprochez les pièces ou reliez-les.',dsComposite:'Section transformée : n = E / {E} MPa. Modules plastiques non calculés avec plusieurs matériaux.',dsBadPart:'Dimensions impossibles : {name}.',dsEmptySolid:'Ajoutez au moins une pièce pleine.',dsFailed:'Calcul impossible pour ce dessin. Vérifiez les pièces superposées ou très rapprochées.',
 dsCopy:'Copier le tableau',dsCopied:'Copié ✓',dsUse:'Ajouter aux sections du pont',dsUsed:'« {name} » ajoutée à l’onglet Sections (E et I<sub>x</sub>). Choisissez-la pour une travée; son poids propre ({w} kN/m) reste à ajouter aux charges permanentes.',dsUseHelp:'Crée une section du pont avec E et I<sub>x</sub>.',dsLimit:'Nombre maximal atteint.',
 dsMethod:'Hypothèses',dsMethodBody:'Éléments finis à six nœuds, formulation de sectionproperties (théorie de Saint-Venant, Pilkey 2002). Aire, inerties et modules exacts pour le contour dessiné; J, C<sub>w</sub>, centre de torsion et aires de cisaillement à moins de 0,1 % de sectionproperties sur les sections de référence. Les pièces en contact sont parfaitement liées. Une ouverture entre deux pièces reste vide. Plusieurs matériaux : section transformée, rapportée au plus grand E (rapport des G pour la torsion); béton non fissuré. S = I / distance à la fibre extrême. Z : axe plastique à aires égales. β<sub>x</sub> positif si la plus grosse semelle est en haut, comprimée par un moment positif; signe inverse pour un moment négatif.'});
Object.assign(words.en,{dsTitle:'Section designer',dsSub:'Draw a section or start from an example; the properties follow every change. Dimensions in mm.',dsOpen:'Section designer',dsOpenSub:'Draw any section: I, J, Cw, centres, moduli',
 dsSection:'Section',dsName:'Name',dsNew:'New section',dsRemoveSection:'Delete this section',dsExamples:'Ready-made examples',dsExamplesHelp:'A click opens the example in a new section; every dimension can be changed.',dsAdd:'Add a part',dsParts:'Parts',dsPartsHelp:'The part at the top of the list is in front: where two parts overlap, it is the one that counts.',dsNoParts:'No part.',
 dsEx_isym:'Symmetric I',dsEx_imono:'Monosymmetric I',dsEx_riveted:'Web + 4 angles',dsEx_composite:'I + concrete slab',dsEx_box:'Box',dsEx_channel:'Channel',dsEx_angle:'Angle',dsEx_tee:'Tee',dsEx_tube:'Round tube',
 dsT_rect:'Plate',dsT_circle:'Solid circle',dsT_tube:'Round tube',dsT_isection:'I-girder',dsT_tee:'Tee',dsT_channel:'Channel',dsT_angle:'Angle',dsT_box:'Box',dsT_riveted:'Web + 4 angles',dsT_polygon:'Polygon',
 dsD_h:'Depth h',dsD_b:'Width b',dsD_d:'Outside diameter d',dsD_t:'Thickness t',dsD_tw:'Web thickness w',dsD_bt:'Top flange b',dsD_tt:'Top flange t',dsD_bb:'Bottom flange b',dsD_tb:'Bottom flange t',dsD_r:'Fillet radius r',dsD_a:'Horizontal leg a',dsD_angle_b:'Vertical leg b',dsD_riveted_a:'Angle, horizontal leg',dsD_riveted_b:'Angle, vertical leg',dsD_riveted_t:'Angle, thickness',dsD_hw:'Web plate, depth',dsD_riveted_tw:'Web plate, thickness',dsD_ot:'Angles above the web',dsD_ob:'Angles below the web',dsD_flange_b:'Flange width b',dsD_flange_t:'Flange thickness t',dsD_box_tw:'Webs, thickness',
 dsX:'Position x',dsY:'Position y',dsRotation:'Rotation (°)',dsMirror:'Mirror',dsVoid:'Void (hole)',dsMaterial:'Material',dsMat_steel:'Steel',dsMat_concrete:'Concrete',dsMat_aluminium:'Aluminum',dsMat_custom:'Other',dsE:'E (MPa)',dsNu:'Poisson’s ratio ν',dsGamma:'Unit weight (kN/m³)',dsPoints:'Vertices x ; y (one per line, paste from Excel works)',dsPointsBad:'Unreadable line. Write “x ; y”, one vertex per line.',
 dsFront:'Forward',dsBack:'Backward',dsDuplicate:'Duplicate',dsDelete:'Delete',dsExplode:'Split into parts',dsPolygonize:'Convert to polygon',dsFlip:'Mirrored copy',
 dsSelect:'Select',dsRectTool:'Plate',dsCircleTool:'Circle',dsPolyTool:'Polygon',dsVoidTool:'Draw a void',dsGrid:'Grid',dsAuto:'auto',dsSnap:'Snap',dsFit:'Fit',dsZoomIn:'Zoom in',dsZoomOut:'Zoom out',dsUndo:'Undo (Ctrl Z)',dsRedo:'Redo (Ctrl Y)',dsMesh:'Mesh',
 dsHint_select:'Drag a part to move it, the background to pan; wheel to zoom.',dsHint_rect:'Drag from one corner of the plate to the other.',dsHint_circle:'Drag from the centre to the edge.',dsHint_polygon:'Click the vertices; close on the first point or with Enter. Shift: horizontal or vertical. Backspace: remove the last one.',
 dsStart:'Pick an example',dsStartSub:'or draw straight away with the tools above.',dsResults:'Properties',dsGeometry:'Geometry',dsElastic:'Elastic bending',dsPlastic:'Plastic bending',dsTorsion:'Torsion and warping',dsShear:'Shear and asymmetry',
 dsR_A:'area',dsR_Atr:'transformed area',dsR_Ag:'actual area',dsR_w:'self-weight',dsR_per:'outer perimeter',dsR_xbar:'from the left',dsR_ybar:'from the bottom',dsR_I1:'major principal axis',dsR_I2:'minor principal axis',dsR_angle:'angle of axis 1',dsR_top:'top fibre',dsR_bottom:'bottom fibre',dsR_left:'left fibre',dsR_right:'right fibre',dsR_pna:'PNA from the bottom',dsR_J:'torsion constant',dsR_Jloose:'parts not connected',dsR_Cw:'warping',dsR_C:'C',dsR_CG:'from G to C (shear centre)',dsR_Av:'shear area',dsR_beta:'asymmetry, top compressed',dsR_betay:'asymmetry, right compressed',
 dsBuiltUp:'Parts in contact: J assumes a continuous connection between them. For a riveted or bolted assembly, the real value lies between the two J.',dsApart:'The section has {n} parts that do not touch: torsion and shear not calculated. Move the parts together or connect them.',dsComposite:'Transformed section: n = E / {E} MPa. No plastic moduli with several materials.',dsBadPart:'Impossible dimensions: {name}.',dsEmptySolid:'Add at least one solid part.',dsFailed:'This drawing cannot be calculated. Check the parts that overlap or almost touch.',
 dsCopy:'Copy the table',dsCopied:'Copied ✓',dsUse:'Add to the bridge sections',dsUsed:'“{name}” added to the Sections tab (E and I<sub>x</sub>). Choose it for a span; its self-weight ({w} kN/m) still has to be added to the permanent loads.',dsUseHelp:'Creates a bridge section with E and I<sub>x</sub>.',dsLimit:'Maximum number reached.',
 dsMethod:'Assumptions',dsMethodBody:'Six-node finite elements, formulation of sectionproperties (Saint-Venant theory, Pilkey 2002). Area, inertias and moduli exact for the outline drawn; J, C<sub>w</sub>, shear centre and shear areas within 0.1% of sectionproperties on the reference sections. Parts in contact are perfectly connected. A gap between two parts stays empty. Several materials: transformed section, referred to the largest E (ratio of G for torsion); uncracked concrete. S = I / distance to the extreme fibre. Z: plastic axis at equal areas. β<sub>x</sub> positive when the larger flange is at the top, compressed by a positive moment; opposite sign for a negative moment.'});

// v1.07: element size, alignment and contact, slab on girders, girders for S6.
Object.assign(words.fr,{dsEx_slab:'Dalle sur poutres',dsCopySection:'Dupliquer cette section',dsFromBridge:'Reprendre une section du pont…',
 dsMeshSize:'Taille des éléments finis (mm). Vide : automatique.',dsMeshAuto:'Taille automatique',dsMeshInfo:'{n} éléments · taille {s} mm',dsMeshInfoAuto:'{n} éléments · taille automatique {s} mm',dsMeshRec:'recommandé : {s} mm',dsMeshFine:'Maillage trop fin pour cette section (plus de 15 000 éléments). Taille minimale : {s} mm.',dsMeshReset:'Revenir à la taille automatique',
 dsMulti:'Sélection multiple',dsMultiHelp:'Maj ou Ctrl + clic : ajouter une pièce à la sélection. La première choisie sert de référence.',dsArrange:'Aligner et coller',dsRefLabel:'Par rapport à',dsRefRest:'Toutes les autres pièces',dsRefTag:'réf.',dsSelCount:'{n} pièces choisies',
 dsAl_left:'Gauche',dsAl_cx:'Centre X',dsAl_right:'Droite',dsAl_top:'Haut',dsAl_cy:'Centre Y',dsAl_bottom:'Bas',dsAlT_left:'Aligner les faces de gauche',dsAlT_cx:'Centrer en X',dsAlT_right:'Aligner les faces de droite',dsAlT_top:'Aligner les faces du haut',dsAlT_cy:'Centrer en Y',dsAlT_bottom:'Aligner les faces du bas',
 dsGlue:'Coller',dsGl_left:'À gauche',dsGl_right:'À droite',dsGl_top:'Dessus',dsGl_bottom:'Dessous',dsGlT_left:'Glisser la pièce contre la face gauche de la référence',dsGlT_right:'Glisser la pièce contre la face droite de la référence',dsGlT_top:'Poser la pièce sur la référence',dsGlT_bottom:'Placer la pièce sous la référence, en contact',dsGlueCentre:'Centrer en collant',
 dsSlabTitle:'Dalle sur poutres',dsSl_n:'Nombre de poutres',dsSl_spacing:'Espacements (mm)',dsSl_spacingHelp:'Une valeur, ou une par intervalle : 2500 ; 2600 ; 2500. La dernière se répète.',dsSl_spacingBad:'Écrivez une ou plusieurs valeurs en mm, séparées par « ; ».',dsSl_left:'Porte-à-faux gauche',dsSl_right:'Porte-à-faux droit',dsSl_t:'Épaisseur de dalle',dsSl_haunch:'Gousset',dsSl_E:'E du béton (MPa)',dsSl_same:'Même profilé pour toutes les poutres',dsSl_all:'Toutes les poutres',dsSl_girder:'Poutre {n}',dsSl_pick:'Changer le profilé…',dsSl_I:'I en plaques',dsSl_help:'Touchez une poutre pour modifier ses dimensions. Changer un paramètre replace les poutres et redessine le béton; les autres pièces d’acier restent.',dsSl_free:'Dessin libre',dsSl_freeHelp:'Enlève le panneau de paramètres; le dessin reste.',
 dsSlabNote:'Tablier à plusieurs poutres : J, C<sub>w</sub> et centre de torsion supposent une section indéformable, dalle et poutres tournant ensemble. Sans entretoises rigides, la dalle fléchit transversalement et la rigidité réelle est plus faible. Pour répartir les charges, utilisez le grillage ou les méthodes S6.',
 dsUseWhere:'Destination',dsUseNew:'Nouvelle section du pont',dsUseReplace:'Remplacer « {name} »',dsUseWhat:'Partie à exporter',dsUseGirder:'Poutre {n} et sa dalle',dsUseWhole:'Section entière (EI)',dsReplace:'Remplacer dans le pont',
 dsCan_girder:'Poutre en I : toutes les dimensions passent au pont, résistance S6 comprise.',dsCan_riveted:'Âme et 4 cornières : toutes les dimensions passent au pont, résistance S6 comprise.',dsCan_slab:'La dalle passe aussi (section mixte).',dsCan_shape:'Forme libre : seuls E et I<sub>x</sub> passent au pont. Résistance S6 offerte pour un I en plaques ou une âme avec 4 cornières égales.',dsCan_dalle:'Dalle non reconnue : seuls E et I<sub>x</sub> passent au pont, sans résistance S6. Il faut une dalle rectangulaire posée au-dessus de l’acier.',
 dsDone_new:'« {name} » ajoutée à l’onglet Sections.',dsDone_old:'« {name} » mise à jour; les travées qui l’utilisent la suivent.',dsDone_fy:'F<sub>y</sub> = {fy} MPa, à vérifier dans « Propriétés de section ».',dsDone_slab:'Section mixte, largeur efficace {b} mm (largeur dessinée) et f′<sub>c</sub> {fc} MPa à vérifier.',dsDone_fillet:'Congés ignorés.',dsDone_ei:'E et I<sub>x</sub> seulement, sans résistance S6; poids propre {w} kN/m à ajouter aux charges permanentes.',
 dsUseHelp:'',dsOpenFailed:'La fenêtre n’a pas pu se dessiner. Rechargez la page; si le problème revient, transmettez ce message :',
 dsHint_touch:'Glissez une pièce pour la déplacer, le fond pour déplacer la vue; deux doigts pour agrandir.'});
Object.assign(words.en,{dsEx_slab:'Slab on girders',dsCopySection:'Duplicate this section',dsFromBridge:'Start from a bridge section…',
 dsMeshSize:'Finite element size (mm). Empty: automatic.',dsMeshAuto:'Automatic size',dsMeshInfo:'{n} elements · size {s} mm',dsMeshInfoAuto:'{n} elements · automatic size {s} mm',dsMeshRec:'recommended: {s} mm',dsMeshFine:'Mesh too fine for this section (more than 15,000 elements). Smallest size: {s} mm.',dsMeshReset:'Back to the automatic size',
 dsMulti:'Multiple selection',dsMultiHelp:'Shift or Ctrl + click: add a part to the selection. The first one picked is the reference.',dsArrange:'Align and join',dsRefLabel:'Relative to',dsRefRest:'All the other parts',dsRefTag:'ref.',dsSelCount:'{n} parts selected',
 dsAl_left:'Left',dsAl_cx:'Centre X',dsAl_right:'Right',dsAl_top:'Top',dsAl_cy:'Centre Y',dsAl_bottom:'Bottom',dsAlT_left:'Align the left faces',dsAlT_cx:'Centre in X',dsAlT_right:'Align the right faces',dsAlT_top:'Align the top faces',dsAlT_cy:'Centre in Y',dsAlT_bottom:'Align the bottom faces',
 dsGlue:'Join',dsGl_left:'On the left',dsGl_right:'On the right',dsGl_top:'On top',dsGl_bottom:'Below',dsGlT_left:'Slide the part against the left face of the reference',dsGlT_right:'Slide the part against the right face of the reference',dsGlT_top:'Set the part on the reference',dsGlT_bottom:'Put the part under the reference, in contact',dsGlueCentre:'Centre when joining',
 dsSlabTitle:'Slab on girders',dsSl_n:'Number of girders',dsSl_spacing:'Spacings (mm)',dsSl_spacingHelp:'One value, or one per interval: 2500 ; 2600 ; 2500. The last one repeats.',dsSl_spacingBad:'Write one or more values in mm, separated by “;”.',dsSl_left:'Left overhang',dsSl_right:'Right overhang',dsSl_t:'Slab thickness',dsSl_haunch:'Haunch',dsSl_E:'Concrete E (MPa)',dsSl_same:'Same shape for all the girders',dsSl_all:'All the girders',dsSl_girder:'Girder {n}',dsSl_pick:'Change the shape…',dsSl_I:'Plate I-girder',dsSl_help:'Tap a girder to edit its dimensions. Changing a parameter puts the girders back in place and redraws the concrete; other steel parts stay.',dsSl_free:'Free drawing',dsSl_freeHelp:'Removes the parameter panel; the drawing stays.',
 dsSlabNote:'Deck with several girders: J, C<sub>w</sub> and the shear centre assume a section that keeps its shape, slab and girders turning together. Without stiff diaphragms the slab bends transversely and the real stiffness is lower. To distribute loads, use the grillage or the S6 methods.',
 dsUseWhere:'Destination',dsUseNew:'New bridge section',dsUseReplace:'Replace “{name}”',dsUseWhat:'Part to export',dsUseGirder:'Girder {n} and its slab',dsUseWhole:'Whole section (EI)',dsReplace:'Replace in the bridge',
 dsCan_girder:'I-girder: every dimension goes to the bridge, S6 resistance included.',dsCan_riveted:'Web and 4 angles: every dimension goes to the bridge, S6 resistance included.',dsCan_slab:'The slab goes too (composite section).',dsCan_shape:'Free shape: only E and I<sub>x</sub> go to the bridge. S6 resistance is available for a plate I-girder or a web with 4 equal angles.',dsCan_dalle:'Slab not recognised: only E and I<sub>x</sub> go to the bridge, without S6 resistance. The slab must be a rectangle set above the steel.',
 dsDone_new:'“{name}” added to the Sections tab.',dsDone_old:'“{name}” updated; the spans using it follow.',dsDone_fy:'F<sub>y</sub> = {fy} MPa, to be checked in “Section properties”.',dsDone_slab:'Composite section; check the effective width {b} mm (width drawn) and f′<sub>c</sub> {fc} MPa.',dsDone_fillet:'Fillets ignored.',dsDone_ei:'E and I<sub>x</sub> only, no S6 resistance; self-weight {w} kN/m to be added to the permanent loads.',
 dsUseHelp:'',dsOpenFailed:'The window could not be drawn. Reload the page; if it happens again, pass on this message:',
 dsHint_touch:'Drag a part to move it, the background to pan; two fingers to zoom.'});

const DS_ADD=['rect','angle','isection','channel','tee','box','circle','tube'],DS_ROUND=['circle','tube'];
const DS_THUMB={isection:{h:100,tw:9,bt:70,tt:12,bb:70,tb:12},imono:{h:100,tw:9,bt:46,tt:9,bb:84,tb:16},riveted:{hw:92,tw:9,a:34,b:30,t:8,ot:5,ob:5},rect:{b:90,h:18},angle:{a:70,b:80,t:12},channel:{h:90,b:46,tw:10,t:12},tee:{h:80,tw:11,b:80,t:13},box:{h:84,b:70,tw:9,tt:10,tb:10},circle:{d:74},tube:{d:80,t:11}};
let dsIndex=0,dsSel=null,dsTool='select',dsDrawVoid=false,dsGrid='auto',dsSnapOn=true,dsShowMesh=false;
let dsView=null,dsData=null,dsKey='',dsToken=0,dsTimer=null,dsSeen='',dsDraft=null,dsGuide=null,dsNote='';
// Selected parts, in the order they were picked; dsSel is the last one (edited).
let dsGroup=[],dsGroupKey='',dsMultiOn=false,dsRef='auto',dsCentreOn=false,dsWhere='new',dsWhat='0';
const dsGroupNow=()=>`${dsIndex}|${dsSel}|${dsParts().length}`;
const dsSelected=()=>dsSel===null||!dsParts()[dsSel]?[]:dsGroupKey===dsGroupNow()&&dsGroup.length?dsGroup:[dsSel];
function dsSelect(list){dsGroup=list;dsSel=list.length?list.at(-1):null;dsGroupKey=dsGroupNow();dsRef='auto';}
function dsPick(i,add){const now=dsSelected();dsSelect(add?now.includes(i)?now.filter(k=>k!==i):[...now,i]:now.length===1&&now[0]===i?[]:[i]);}
const dsAdding=e=>e.shiftKey||e.ctrlKey||e.metaKey||dsMultiOn;
// Reference of the alignment and the parts that move.
function dsArrangeSet(){
 const sel=dsSelected(),n=dsParts().length;let ref=dsRef==='auto'?sel.length>1?sel[0]:n===2?1-sel[0]:'rest':dsRef;
 const rest=dsParts().map((_,i)=>i).filter(i=>!sel.includes(i));if(ref==='rest'&&!rest.length||ref!=='rest'&&!dsParts()[ref])ref=sel[0];
 return {ref,refs:ref==='rest'?rest:[ref],moving:sel.filter(i=>i!==ref)};
}
const dsOpenNow=()=>!!$('#designer-dialog')?.open;
const dsList=()=>model.drawn_sections??=[];
const dsCurrent=()=>dsList()[dsIndex]||null;
const dsParts=()=>dsCurrent()?.parts||[];
const dsFill=(key,values)=>t(key).replace(/\{(\w+)\}/g,(_,k)=>values[k]);

// --- section list and edits ------------------------------------------------
function dsFreeName(base){const names=new Set(dsList().map(s=>s.name));let name=base,k=2;while(names.has(name))name=`${base} (${k++})`;return name.slice(0,60);}
function dsEnsure(name){
 if(!dsCurrent()){dsList().push({name:dsFreeName(name||t('dsSection')),parts:[]});dsIndex=dsList().length-1;}
 return dsCurrent();
}
function dsCommit({side=true}={}){dsNote='';updateProjectState();dsSeen=dsSignature();if(side)dsRenderSide();dsRenderCanvas();dsRequest();}
const dsSignature=()=>JSON.stringify(model?.drawn_sections||[]);
function dsUseExample(id){
 const ex=DS_EXAMPLES.find(e=>e.id===id);if(!ex)return;const name=t('dsEx_'+id),cur=dsCurrent();
 if(cur&&!cur.parts.length){cur.parts=ex.parts();cur.slab=ex.slab?.()||null;cur.name=dsFreeName(name);}
 else{if(dsList().length>=20){dsSay(t('dsLimit'));return;}dsList().push({name:dsFreeName(name),parts:ex.parts(),slab:ex.slab?.()||null});dsIndex=dsList().length-1;}
 dsSel=dsParts().length===1?0:null;dsTool='select';dsView=null;dsNote='';dsCommit();dsRenderTools();
}
function dsAddPart(part){
 dsEnsure();if(dsParts().length>=60){dsSay(t('dsLimit'));return;}
 dsParts().push(part);dsSel=dsParts().length-1;dsCommit();
}
// A new part lands on top of the drawing, on its axis.
function dsAddType(type){
 const b=dsBounds(),part=dsPart(type);
 if(b){part.x=dsTidy((b[0]+b[2])/2);part.y=b[3];if(DS_ROUND.includes(type))part.y=dsTidy(b[3]+part.dims.d/2);}
 dsAddPart(part);if(!dsInView())dsView=null,dsRenderCanvas();
}
function dsBounds(parts=dsParts()){
 const pts=parts.filter(p=>!dsPartError(p)).flatMap(p=>dsRings(p).flat());if(!pts.length)return null;
 let a=[Infinity,Infinity,-Infinity,-Infinity];for(const [x,y] of pts)a=[Math.min(a[0],x),Math.min(a[1],y),Math.max(a[2],x),Math.max(a[3],y)];return a.map(dsTidy);
}
const dsPartName=p=>`${t('dsT_'+p.type)}${p.void?` · ${t('dsVoid').toLowerCase()}`:''}`;
function dsPartSize(p){const d=p.dims,f=v=>qbFmtInput(+(+v).toFixed(2));return p.type==='polygon'?`${p.points.length} pts`:DS_ROUND.includes(p.type)?`Ø ${f(d.d)}`:p.type==='rect'?`${f(d.b)} × ${f(d.h)}`:p.type==='angle'?`${f(d.a)} × ${f(d.b)} × ${f(d.t)}`:p.type==='riveted'?`h ${f(d.hw+d.ot+d.ob)}`:`h ${f(d.h)}`;}
const dsDimLabel=(type,k)=>{const own={riveted:`dsD_riveted_${k}`,angle:`dsD_angle_${k}`,box:`dsD_box_${k}`}[type];if(own&&words[lang][own])return t(own);if(['tee','channel'].includes(type)&&'bt'.includes(k))return t('dsD_flange_'+k);return t('dsD_'+k);};

// --- calculation --------------------------------------------------------------
function dsProblem(){
 const parts=dsParts(),bad=parts.find(p=>dsPartError(p));
 if(bad)return dsFill('dsBadPart',{name:dsPartName(bad)});
 if(parts.length&&parts.every(p=>p.void))return t('dsEmptySolid');
 return null;
}
function dsRequest(delay=140){
 clearTimeout(dsTimer);const token=++dsToken;
 if(!dsParts().length||dsProblem()){dsData=null;dsKey='';dsRenderResults();return;}
 const outlines=dsOutlines(dsParts()),mesh_size=dsCurrent().mesh_size||null,key=JSON.stringify([outlines,mesh_size]);
 if(key===dsKey&&dsData&&!dsData.error){dsRenderResults();return;}
 $('#ds-results')?.classList.add('stale');
 dsTimer=setTimeout(async()=>{
  let data;try{data=await solver.request('drawn_section',{outlines,mesh_size});}catch(e){if(!dsMeshError(String(e)))console.error(e);data={error:String(e)};}
  if(token!==dsToken)return;dsData=data;dsKey=key;dsRenderResults();dsRenderCanvas();
 },delay);
}

// --- window -----------------------------------------------------------------------
// Phone or small window: full-screen sheet in the top layer of the browser, so
// neither a computed position nor another element can hide it.
const dsPhone=()=>matchMedia('(max-width:920px),(max-height:520px)').matches;
function dsShow(dlg){
 if(dlg.open){if(!dlg.classList.contains('ds-sheet'))qbFloat(dlg);return;}
 const phone=dsPhone();dlg.classList.toggle('ds-sheet',phone);
 try{if(phone){document.documentElement.classList.add('ds-lock');dlg.classList.remove('qb-float');dlg.removeAttribute('style');dlg.showModal();}else qbFloat(dlg);}
 catch(e){console.warn(e);dlg.classList.add('ds-sheet');dlg.setAttribute('open','');}
}
function dsClose(){const dlg=$('#designer-dialog');try{dlg.close();}catch(e){dlg.removeAttribute('open');}document.documentElement.classList.remove('ds-lock');}
function openDesigner(){
 if(!model)return;let dlg=$('#designer-dialog');
 if(!dlg){dlg=document.createElement('dialog');dlg.id='designer-dialog';dlg.className='section-dialog designer-dialog';document.body.appendChild(dlg);dlg.addEventListener('close',()=>{dsDraft=null;clearTimeout(dsTimer);document.documentElement.classList.remove('ds-lock');});}
 dsIndex=Math.max(0,Math.min(dsIndex,dsList().length-1));dsSel=null;dsTool='select';dsNote='';dsWhere='new';dsWhat='0';dsSeen=dsSignature();
 // Shown first: a drawing error must never keep the window closed.
 dsShow(dlg);
 try{dsRenderAll();dsView=null;dsRenderCanvas();dsRequest(0);}
 catch(e){console.error(e);dlg.innerHTML=`<div class="sp-head"><div><b>${t('dsTitle')}</b></div><button type="button" class="icon-button sp-close" data-ds-close aria-label="${t('spClose')}">×</button></div><p class="axle-warning">⚠ ${t('dsOpenFailed')} ${esc(e)}</p>`;}
 if(window.ResizeObserver&&!dlg.dataset.sized){dlg.dataset.sized='1';let w=0;new ResizeObserver(()=>{const c=$('#ds-canvas');if(!c||!dlg.open)return;const k=c.clientWidth+'x'+c.clientHeight;if(k!==w){w=k;dsView=null;dsRenderCanvas();}}).observe(dlg);}
}
function dsRenderAll(){
 const dlg=$('#designer-dialog');if(!dlg)return;
 dlg.innerHTML=`<div class="sp-head"><div><b>${t('dsTitle')}</b><small>${t('dsSub')}</small></div><button type="button" class="icon-button sp-close" data-ds-close title="${t('spClose')}" aria-label="${t('spClose')}">×</button></div>
 <div class="ds-body"><div class="ds-side" id="ds-side"></div><div class="ds-stage"><div class="ds-tools" id="ds-tools"></div><div class="ds-canvas" id="ds-canvas" tabindex="0"></div><div class="ds-status"><span id="ds-hint"></span><span id="ds-mesh-info"></span><output id="ds-coords"></output></div></div><div class="ds-results sp-results" id="ds-results" aria-live="polite"></div></div>
 <details class="sp-notes"><summary>${t('dsMethod')}</summary><p>${t('dsMethodBody')}</p></details>
 <div class="sp-foot ds-foot"><span id="ds-note" role="status"></span><span class="ds-export" id="ds-export"></span><button type="button" class="primary sp-ok" data-ds-close>OK</button></div>`;
 dsRenderSide();dsRenderTools();dsRenderCanvas();dsRenderResults();
}
function dsSay(html){dsNote=html;const n=$('#ds-note');if(n)n.innerHTML=html||dsCanHelp();}
const DS_ICONS={select:'M4 2.5l11 6-4.8 1.4L7.7 15z',rect:'M2.5 5.5h13v7h-13z',circle:'M9 2.8a6.2 6.2 0 1 0 .01 0z',polygon:'M3 6.5l6-4 6.5 4.5-2.5 8H4.5z',undo:'M6.5 3L3 6.5 6.5 10M3.5 6.5H11a4 4 0 0 1 0 8H7',redo:'M11.5 3L15 6.5 11.5 10M14.500 6.5H7a4 4 0 0 0 0 8h4',copy:'M6.5 6.5H15V15H6.500zM11.500 6.500V3H3v8.500h3.500',left:'M3 2v14M5.500 5h9v3h-9zM5.500 10.500h6v3h-6z',cx:'M9 2v14M4 5h10v3H4zM6 10.500h6v3H6z',right:'M15 2v14M3.500 5h9v3h-9zM6.500 10.500h6v3h-6z',top:'M2 3h14M5 5.500v9h3v-9zM10.500 5.500v6h3v-6z',cy:'M2 9h14M5 4v10h3V4zM10.500 6v6h3V6z',bottom:'M2 15h14M5 3.500v9h3v-9zM10.500 6.500v6h3v-6z',fit:'M3 7V3h4M11 3h4v4M15 11v4h-4M7 15H3v-4'};
const dsIcon=k=>`<svg viewBox="0 0 18 18" aria-hidden="true"><path d="${DS_ICONS[k]}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
const DS_GLUE={left:['M9 3h6v12H9z','M3 6h6v6H3z'],right:['M3 3h6v12H3z','M9 6h6v6H9z'],top:['M3 9h12v6H3z','M6 3h6v6H6z'],bottom:['M3 3h12v6H3z','M6 9h6v6H6z']};
const dsGlueIcon=k=>`<svg viewBox="0 0 18 18" aria-hidden="true"><path d="${DS_GLUE[k][0]}" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="${DS_GLUE[k][1]}" fill="currentColor"/></svg>`;
function dsRenderTools(){
 const box=$('#ds-tools');if(!box)return;
 const tool=(k,label)=>`<button type="button" data-ds-tool="${k}" class="${dsTool===k?'active':''}" aria-pressed="${dsTool===k}">${dsIcon(k)}<span>${t(label)}</span></button>`;
 box.innerHTML=`<div class="segmented small" role="group" aria-label="${t('dsTitle')}">${tool('select','dsSelect')}${tool('rect','dsRectTool')}${tool('circle','dsCircleTool')}${tool('polygon','dsPolyTool')}</div>
 ${dsTool==='select'?'':`<label class="ds-check"><input type="checkbox" id="ds-void" ${dsDrawVoid?'checked':''}>${t('dsVoidTool')}</label>`}
 <span class="ds-gap"></span><label class="ds-check"><input type="checkbox" id="ds-mesh" ${dsShowMesh?'checked':''}>${t('dsMesh')}</label><span class="ds-check ds-size" title="${t('dsMeshSize')}"><input type="text" inputmode="decimal" autocomplete="off" id="ds-mesh-size" aria-label="${t('dsMeshSize')}" value="${dsCurrent()?.mesh_size?qbFmtInput(dsCurrent().mesh_size):''}" placeholder="${t('dsAuto')}"> mm <button type="button" data-ds-do="mesh-auto" id="ds-mesh-auto" title="${t('dsMeshReset')}" ${dsCurrent()?.mesh_size?'':'hidden'}>${t('dsAuto')}</button></span><label class="ds-check"><input type="checkbox" id="ds-snap" ${dsSnapOn?'checked':''}>${t('dsSnap')}</label>
 <label class="ds-check">${t('dsGrid')} <select id="ds-grid">${['auto',1,5,10,25,50,100].map(v=>`<option value="${v}" ${String(dsGrid)===String(v)?'selected':''}>${v==='auto'?t('dsAuto'):`${v} mm`}</option>`).join('')}</select></label>
 <span class="ds-buttons"><button type="button" data-ds-do="undo" title="${t('dsUndo')}" aria-label="${t('dsUndo')}">${dsIcon('undo')}</button><button type="button" data-ds-do="redo" title="${t('dsRedo')}" aria-label="${t('dsRedo')}">${dsIcon('redo')}</button><button type="button" data-ds-do="out" title="${t('dsZoomOut')}" aria-label="${t('dsZoomOut')}">−</button><button type="button" data-ds-do="in" title="${t('dsZoomIn')}" aria-label="${t('dsZoomIn')}">+</button><button type="button" data-ds-do="fit" title="${t('dsFit')}" aria-label="${t('dsFit')}">${dsIcon('fit')}</button></span>`;
 $('#ds-hint').textContent=t(dsTool==='select'&&matchMedia('(pointer:coarse)').matches?'dsHint_touch':'dsHint_'+dsTool);$('#ds-canvas').dataset.tool=dsTool;
}
function dsThumb(parts){
 const b=dsBounds(parts),k=Math.min(46/(b[2]-b[0]),38/(b[3]-b[1])),X=x=>(27+(x-(b[0]+b[2])/2)*k).toFixed(1),Y=y=>(22-(y-(b[1]+b[3])/2)*k).toFixed(1);
 return `<svg viewBox="0 0 54 44" aria-hidden="true">${parts.map(p=>`<path fill-rule="evenodd" class="ds-m-${p.material}" d="${dsRings(p).map(r=>`M${r.map(([x,y])=>`${X(x)} ${Y(y)}`).join('L')}Z`).join('')}"/>`).join('')}</svg>`;
}
function dsExampleThumb(id){
 if(id==='composite')return dsThumb([dsPart('isection',{dims:{...DS_THUMB.imono,h:74}}),dsPart('rect',{material:'concrete',y:74,dims:{b:120,h:20}})]);
 if(id==='slab')return dsThumb(dsSlabParts({n:4,spacings:[55],left:27,right:27,t:16,haunch:0},[dsPart('isection',{dims:{h:62,tw:6,bt:26,tt:7,bb:30,tb:8,r:0}})]));
 return dsThumb([dsPart(id==='isym'||id==='imono'?'isection':id,{dims:DS_THUMB[id==='isym'?'isection':id]})]);
}
const dsGallery=()=>`<div class="ds-gallery">${DS_EXAMPLES.map(e=>`<button type="button" data-ds-example="${e.id}">${dsExampleThumb(e.id)}<span>${t('dsEx_'+e.id)}</span></button>`).join('')}</div>`;
const dsNum=(key,label,value,min,max)=>`<label class="field"><span>${label}</span><input type="number" step="any" data-ds="${key}" value="${value}" min="${min}" max="${max}"></label>`;
function dsRenderSide(){
 const box=$('#ds-side');if(!box)return;const list=dsList(),cur=dsCurrent(),parts=dsParts(),p=parts[dsSel],open=box.querySelector('.ds-examples')?.open,top=box.scrollTop,sel=dsSelected(),ref=sel.length?dsArrangeSet().ref:null;
 const girders=model.sections.map((q,i)=>[q,i]).filter(([q])=>q.kind==='girder'),bridge=girders.length?`<select id="ds-from-bridge" class="ds-from" aria-label="${t('dsFromBridge')}"><option value="">${t('dsFromBridge')}</option>${girders.map(([q,i])=>`<option value="${i}">${esc(q.name)}</option>`).join('')}</select>`:'';
 let h='';
 if(cur)h+=`<div class="ds-section-row"><select id="ds-section" aria-label="${t('dsSection')}">${list.map((s,i)=>`<option value="${i}" ${i===dsIndex?'selected':''}>${esc(s.name)}</option>`).join('')}</select><button type="button" data-ds-do="new" title="${t('dsNew')}" aria-label="${t('dsNew')}">+</button><button type="button" data-ds-do="copy-section" title="${t('dsCopySection')}" aria-label="${t('dsCopySection')}">${dsIcon('copy')}</button><button type="button" data-ds-do="remove" title="${t('dsRemoveSection')}" aria-label="${t('dsRemoveSection')}">×</button></div><label class="field ds-name"><span>${t('dsName')}</span><input id="ds-name" maxlength="60" value="${esc(cur.name)}"></label>`;
 h+=bridge;if(cur?.slab)h+=dsSlabPanel(cur);
 if(parts.length)h+=`<details class="ds-examples" ${open?'open':''}><summary>${t('dsExamples')}</summary><p class="help">${t('dsExamplesHelp')}</p>${dsGallery()}</details>`;
 h+=`<h3>${t('dsAdd')}</h3><div class="ds-add">${DS_ADD.map(k=>`<button type="button" data-ds-add="${k}" title="${t('dsT_'+k)}" aria-label="${t('dsAdd')} : ${t('dsT_'+k)}">${dsThumb([dsPart(k,{dims:DS_THUMB[k]})])}<span>${t('dsT_'+k)}</span></button>`).join('')}</div>`;
 if(parts.length){
  h+=`<h3 title="${t('dsPartsHelp')}">${t('dsParts')} · ${parts.length}</h3><div class="ds-parts">${parts.map((q,i)=>`<button type="button" data-ds-part="${i}" class="${sel.includes(i)?'active':''}" aria-pressed="${sel.includes(i)}"><i class="ds-swatch ds-m-${q.void?'void':q.material}"></i><b>${dsPartName(q)}${sel.length>1&&i===ref?` <em>${t('dsRefTag')}</em>`:''}</b><small>${dsPartSize(q)}</small></button>`).reverse().join('')}</div>`;
  if(parts.length>1)h+=`<label class="ds-check ds-multi"><input type="checkbox" id="ds-multi" ${dsMultiOn?'checked':''}>${t('dsMulti')}</label><p class="help">${t('dsMultiHelp')} ${t('dsPartsHelp')}</p>`;
 }
 if(p&&parts.length>1)h+=dsArrangePanel();
 if(p){
  h+=`<div class="ds-edit"><h3>${dsPartName(p)}</h3><div class="sp-grid">${Object.keys(DS_DIMS[p.type]).map(k=>dsNum('dims.'+k,dsDimLabel(p.type,k),p.dims[k],['r','ot','ob'].includes(k)?0:.1,50000)).join('')}${dsNum('x',t('dsX'),p.x,-50000,50000)}${dsNum('y',t('dsY'),p.y,-50000,50000)}${dsNum('rotation',t('dsRotation'),p.rotation,-360,360)}</div>`;
  if(p.type==='polygon')h+=`<label class="field"><span>${t('dsPoints')}</span><textarea id="ds-points" rows="${Math.min(10,p.points.length+1)}" spellcheck="false">${dsPointsText(p)}</textarea></label>`;
  h+=`<div class="ds-flags"><label class="ds-check"><input type="checkbox" data-ds-flag="mirror" ${p.mirror?'checked':''}>${t('dsMirror')}</label><label class="ds-check"><input type="checkbox" data-ds-flag="void" ${p.void?'checked':''}>${t('dsVoid')}</label></div>`;
  if(!p.void){h+=`<div class="sp-grid"><label class="field"><span>${t('dsMaterial')}</span><select id="ds-material">${Object.keys(DS_MATERIALS).map(k=>`<option value="${k}" ${p.material===k?'selected':''}>${t('dsMat_'+k)}</option>`).join('')}</select></label>${dsNum('E',t('dsE'),p.E,1,1000000)}${p.material==='custom'?dsNum('nu',t('dsNu'),p.nu,0,.49)+dsNum('gamma',t('dsGamma'),p.gamma,0,300):''}</div>`;}
  h+=`<div class="ds-actions">${[['duplicate','dsDuplicate'],['flip','dsFlip'],...(parts.length>1?[['front','dsFront'],['back','dsBack']]:[]),...(dsExplode(p)?[['explode','dsExplode']]:[]),...(p.type!=='polygon'&&dsLocalRings(p).length===1&&!DS_ROUND.includes(p.type)?[['polygon','dsPolygonize']]:[]),['delete','dsDelete']].map(([k,l])=>`<button type="button" data-ds-do="${k}">${t(l)}</button>`).join('')}</div></div>`;
 }
 box.innerHTML=h;box.scrollTop=top;
}
function dsArrangePanel(){
 const {ref}=dsArrangeSet(),sel=dsSelected(),parts=dsParts(),solo=sel.length===1;
 return `<div class="ds-arrange"><h3>${t('dsArrange')}${solo?'':` · ${dsFill('dsSelCount',{n:sel.length})}`}</h3><label class="field"><span>${t('dsRefLabel')}</span><select id="ds-ref">${sel.length<parts.length?`<option value="rest" ${ref==='rest'?'selected':''}>${t('dsRefRest')}</option>`:''}${parts.map((q,i)=>solo&&i===dsSel?'':`<option value="${i}" ${i===ref?'selected':''}>${i+1}. ${dsPartName(q)} · ${dsPartSize(q)}</option>`).join('')}</select></label>
 <div class="ds-align">${['left','cx','right','top','cy','bottom'].map(k=>`<button type="button" data-ds-align="${k}" title="${t('dsAlT_'+k)}" aria-label="${t('dsAlT_'+k)}">${dsIcon(k)}<span>${t('dsAl_'+k)}</span></button>`).join('')}</div>
 <div class="ds-glue-head"><b>${t('dsGlue')}</b><label class="ds-check"><input type="checkbox" id="ds-centre" ${dsCentreOn?'checked':''}>${t('dsGlueCentre')}</label></div><div class="ds-align ds-glue">${['left','right','top','bottom'].map(k=>`<button type="button" data-ds-glue="${k}" title="${t('dsGlT_'+k)}" aria-label="${t('dsGlT_'+k)}">${dsGlueIcon(k)}<span>${t('dsGl_'+k)}</span></button>`).join('')}</div></div>`;
}
// --- slab on girders -----------------------------------------------------------------
const dsSlabGirders=()=>dsParts().map((p,i)=>[p,i]).filter(([p])=>dsIsGirder(p)).sort((a,b)=>a[0].x-b[0].x).slice(0,dsCurrent()?.slab?.n||0);
// Shapes to copy: generic ones, steel girders of the bridge and of the drawings.
function dsShapeSources(){
 const out=[['t:isection',t('dsSl_I')],['t:riveted',t('dsT_riveted')]];
 model.sections.forEach((q,i)=>{if(q.kind==='girder')out.push(['b:'+i,q.name]);});
 dsList().forEach((q,i)=>{if(i!==dsIndex&&dsReadGirder(q.parts.filter(p=>p.material!=='concrete')))out.push(['d:'+i,`${q.name} (${t('dsTitle').toLowerCase()})`]);});return out;
}
function dsShapeFrom(source){
 const [kind,k]=source.split(':');if(kind==='t')return dsPart(k,k==='isection'?{dims:DS_GIRDER}:{});
 if(kind==='b')return dsFromBridge({...model.sections[k],composite:null})[0];
 const g=dsReadGirder(dsList()[k].parts.filter(p=>p.material!=='concrete'));return dsPart(g.type,{dims:g.dims});
}
function dsSlabPanel(cur){
 const s={...DS_SLAB,...cur.slab},num=(k,min,max)=>`<label class="field"><span>${t('dsSl_'+k)}</span><input type="number" step="any" data-ds-slab="${k}" value="${s[k]}" min="${min}" max="${max}"></label>`;
 const pick=i=>`<select data-ds-shape-of="${i}" aria-label="${t('dsSl_pick')}"><option value="">${t('dsSl_pick')}</option>${dsShapeSources().map(([v,n])=>`<option value="${v}">${esc(n)}</option>`).join('')}</select>`;
 const rows=dsSlabGirders().slice(0,s.same?1:99);
 return `<div class="ds-slab"><h3>${t('dsSlabTitle')}</h3><div class="sp-grid">${num('n',1,12)}${num('t',10,2000)}${num('left',0,20000)}${num('right',0,20000)}${num('haunch',0,1000)}${num('E',100,100000)}</div>
 <label class="field"><span>${t('dsSl_spacing')}</span><input id="ds-spacings" value="${s.spacings.map(v=>qbFmtInput(v).replace(/\s/g,'')).join(' ; ')}" inputmode="text" autocomplete="off"></label><p class="help">${t('dsSl_spacingHelp')}</p>
 <label class="ds-check"><input type="checkbox" id="ds-same" ${s.same?'checked':''}>${t('dsSl_same')}</label>
 <div class="ds-girders">${rows.map(([p,i],n)=>`<div><button type="button" data-ds-part="${i}" class="${dsSelected().includes(i)?'active':''}">${s.same?t('dsSl_all'):dsFill('dsSl_girder',{n:n+1})} <small>${dsPartSize(p)}</small></button>${pick(n)}</div>`).join('')}</div>
 <p class="help">${t('dsSl_help')}</p><button type="button" class="ds-link" data-ds-do="slab-free" title="${t('dsSl_freeHelp')}">${t('dsSl_free')}</button></div>`;
}
// Redraws the deck; the selected girder stays selected.
function dsSlabApply(changed=null){
 const cur=dsCurrent(),list=dsSlabGirders(),at=list.findIndex(([,i])=>i===dsSel);
 if(changed&&cur.slab.same)for(const [p] of list)Object.assign(p,{type:changed.type,dims:clone(changed.dims),material:changed.material,E:changed.E,nu:changed.nu,gamma:changed.gamma});
 cur.parts=dsSlabParts(cur.slab,cur.parts);dsSel=at>=0&&at<cur.slab.n?at:null;
}
const dsPointsText=p=>p.points.map(q=>dsPlace(p,q).map(v=>qbFmtInput(dsTidy(v)).replace(/[\s  ]/g,'')).join(' ; ')).join('\n');
// "x ; y" per line; tabs (Excel) and spaces also separate the two values.
function dsReadPoints(text){
 const out=[];
 for(const line of text.split(/\r?\n/)){
  if(!line.trim())continue;const cells=line.trim().split(/\s*[;\t]\s*|\s+/).map(c=>qbParse(c));
  if(cells.length!==2||cells.some(v=>v===null||!Number.isFinite(v)||Math.abs(v)>50000))return null;out.push(cells);
 }
 return out.length>=3&&out.length<=400?out:null;
}

// --- drawing ------------------------------------------------------------------------
function dsFitView(){
 const c=$('#ds-canvas'),W=c?.clientWidth||600,H=c?.clientHeight||400,b=dsBounds()||[-300,-50,300,550],w=Math.max(b[2]-b[0],10),h=Math.max(b[3]-b[1],10);
 const k=Math.min((W-(W<560?124:190))/w,(H-124)/h);dsView={x:(b[0]+b[2])/2,y:(b[1]+b[3])/2,k:Math.max(k,.005)};
}
function dsInView(){const c=$('#ds-canvas'),b=dsBounds();if(!c||!b||!dsView)return false;const [x0,y0]=dsToPx([b[0],b[3]]),[x1,y1]=dsToPx([b[2],b[1]]);return x0>10&&y0>10&&x1<c.clientWidth-10&&y1<c.clientHeight-10;}
const dsToPx=([x,y])=>{const c=$('#ds-canvas');return [c.clientWidth/2+(x-dsView.x)*dsView.k,c.clientHeight/2-(y-dsView.y)*dsView.k];};
function dsToMm(e){const c=$('#ds-canvas'),r=c.getBoundingClientRect();return [dsView.x+(e.clientX-r.left-c.clientLeft-c.clientWidth/2)/dsView.k,dsView.y-(e.clientY-r.top-c.clientTop-c.clientHeight/2)/dsView.k];}
function dsNice(min){for(let p=.1;;p*=10)for(const m of [1,2,5])if(m*p>=min)return +(m*p).toPrecision(3);}
const dsStep=()=>dsGrid==='auto'?dsNice(9/dsView.k):Number(dsGrid);
function dsRenderCanvas(){
 const c=$('#ds-canvas');if(!c||!model||!c.clientWidth)return;if(!dsView)dsFitView();
 const W=c.clientWidth,H=c.clientHeight,P=dsToPx,parts=dsParts(),f=v=>v.toFixed(1),line=(a,b,cls)=>`<line x1="${f(a[0])}" y1="${f(a[1])}" x2="${f(b[0])}" y2="${f(b[1])}" class="${cls}"/>`;
 const sel=dsSelected(),ref=sel.length>1?dsArrangeSet().ref:null;let g='';
 // Grid: at least 9 px between lines, a stronger one every five.
 let step=dsStep();while(step*dsView.k<7)step*=step*5*dsView.k<7?5:2;
 const x0=dsView.x-W/2/dsView.k,y0=dsView.y-H/2/dsView.k,minor=[],major=[];
 for(let i=Math.ceil(x0/step);i*step<x0+W/dsView.k;i++)(i%5?minor:major).push(`M${f(P([i*step,0])[0])} 0V${H}`);
 for(let i=Math.ceil(y0/step);i*step<y0+H/dsView.k;i++)(i%5?minor:major).push(`M0 ${f(P([0,i*step])[1])}H${W}`);
 g+=`<path d="${minor.join('')}" class="ds-grid"/><path d="${major.join('')}" class="ds-grid ds-major"/>`;
 parts.forEach((p,i)=>{
  if(dsPartError(p))return;
  const d=dsRings(p).map(r=>`M${r.map(q=>P(q).map(f).join(' ')).join('L')}Z`).join('');
  g+=`<path d="${d}" fill-rule="evenodd" data-ds-shape="${i}" class="ds-shape ds-m-${p.void?'void':p.material}${sel.includes(i)?' selected':''}${sel.length>1&&i===ref?' ds-is-ref':''}"/>`;
 });
 const data=dsData&&!dsData.error&&!dsMoving?dsData:null,b=dsBounds();
 if(data&&dsShowMesh&&data.mesh){const n=data.mesh.nodes,q=data.mesh.triangles,at=k=>P([n[2*k],n[2*k+1]]).map(f).join(' ');let d='';for(let k=0;k<q.length;k+=3)d+=`M${at(q[k])}L${at(q[k+1])}L${at(q[k+2])}Z`;g+=`<path d="${d}" class="ds-mesh"/>`;}
 if(b&&parts.length){
  // Overall dimensions.
  const [l,top]=P([b[0],b[3]]),[r,bot]=P([b[2],b[1]]),yd=bot+34,xd=r+40;
  g+=`<path d="M${f(l)} ${f(yd)}H${f(r)}M${f(l)} ${f(yd-5)}v10M${f(r)} ${f(yd-5)}v10M${f(xd)} ${f(top)}V${f(bot)}M${f(xd-5)} ${f(top)}h10M${f(xd-5)} ${f(bot)}h10" class="ds-dim"/><text x="${f((l+r)/2)}" y="${f(yd+15)}" text-anchor="middle" class="ds-text">${qbFmtInput(+(b[2]-b[0]).toFixed(2))}</text><text x="${f(xd+8)}" y="${f((top+bot)/2+4)}" class="ds-text">${qbFmtInput(+(b[3]-b[1]).toFixed(2))}</text>`;
  if(data)g+=dsMarks(data,b,line);
 }
 g+=dsHandles(P,f)+dsDraftSvg(P,f);
 if(dsGuide)g+=(dsGuide.x!==null&&dsGuide.x!==undefined?line([P([dsGuide.x,0])[0],0],[P([dsGuide.x,0])[0],H],'ds-guide'):'')+(dsGuide.y!==null&&dsGuide.y!==undefined?line([0,P([0,dsGuide.y])[1]],[W,P([0,dsGuide.y])[1]],'ds-guide'):'');
 c.querySelector('svg')?.remove();
 c.insertAdjacentHTML('afterbegin',`<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(dsCurrent()?.name||t('dsTitle'))}">${g}</svg>`);
 const start=c.querySelector('.ds-start'),want=!parts.length&&dsTool==='select';
 if(want&&!start)c.insertAdjacentHTML('beforeend',`<div class="ds-start"><b>${t('dsStart')}</b><span>${t('dsStartSub')}</span>${dsGallery()}</div>`);else if(!want)start?.remove();
}
// Centroid, shear centre, principal and plastic axes.
function dsMarks(data,b,line){
 const P=dsToPx,G=P(data.centroid),[l,top]=P([b[0],b[3]]),[r,bot]=P([b[2],b[1]]),out=16;let g='';
 // Each axis stops just outside the section.
 const axis=(deg,cls,name)=>{
  const a=deg*Math.PI/180,u=[Math.cos(a),-Math.sin(a)],reach=s=>Math.min(...[[u[0]*s,s*u[0]>0?r+out-G[0]:G[0]-l+out],[u[1]*s,s*u[1]>0?bot+out-G[1]:G[1]-top+out]].map(([c,d])=>Math.abs(c)<1e-9?Infinity:d/Math.abs(c))),e=reach(1),q=reach(-1);
  g+=line([G[0]-u[0]*q,G[1]-u[1]*q],[G[0]+u[0]*e,G[1]+u[1]*e],cls)+`<text x="${(G[0]+u[0]*(e+9)).toFixed(1)}" y="${(G[1]+u[1]*(e+9)+4).toFixed(1)}" text-anchor="middle" class="ds-text ${cls}-text">${name}</text>`;
 };
 const turned=Math.abs(data.angle)>.05&&Math.abs(Math.abs(data.angle)-90)>.05;
 axis(0,'ds-axis','x');axis(90,'ds-axis','y');if(turned){axis(data.angle,'ds-axis12','1');axis(data.angle+90,'ds-axis12','2');}
 if(data.plastic_axes){const y=P([0,data.plastic_axes[1]])[1];if(Math.abs(y-G[1])>2)g+=line([P([b[0],0])[0]-10,y],[P([b[2],0])[0]+10,y],'ds-pna')+`<text x="${P([b[0],0])[0]-13}" y="${y+4}" text-anchor="end" class="ds-text ds-pna-text">${lang==='fr'?'ANP':'PNA'}</text>`;}
 g+=`<g transform="translate(${G[0].toFixed(1)} ${G[1].toFixed(1)})" class="ds-g"><circle r="6.5"/><path d="M0 0V-6.500A6.500 6.500 0 0 1 6.500 0ZM0 0V6.500A6.500 6.500 0 0 1 -6.500 0Z"/><text x="10" y="-8" class="ds-text">G</text></g>`;
 if(data.shear_centre){const C=P(data.shear_centre),near=Math.hypot(C[0]-G[0],C[1]-G[1])<16;g+=`<g transform="translate(${C[0].toFixed(1)} ${C[1].toFixed(1)})" class="ds-c"><circle r="4.500"/><path d="M-9 0H9M0 -9V9"/><text x="10" y="${near?18:-8}" class="ds-text">C</text></g>`;}
 return g;
}
function dsHandles(P,f){
 const p=dsParts()[dsSel];if(!p||dsTool!=='select'||dsPartError(p))return '';
 if(p.type!=='polygon'){const [x,y]=P([p.x,p.y]);return `<circle cx="${f(x)}" cy="${f(y)}" r="3.5" class="ds-ref"/>`;}
 const pts=p.points.map(q=>P(dsPlace(p,q)));if(pts.length>80)return '';
 return pts.map((q,i)=>{const n=pts[(i+1)%pts.length];return `<circle cx="${f((q[0]+n[0])/2)}" cy="${f((q[1]+n[1])/2)}" r="4" class="ds-mid" data-ds-mid="${i}"/>`;}).join('')+pts.map((q,i)=>`<rect x="${f(q[0]-4.5)}" y="${f(q[1]-4.5)}" width="9" height="9" class="ds-vertex" data-ds-vertex="${i}"/>`).join('');
}
function dsDraftSvg(P,f){
 if(!dsDraft)return '';const d=dsDraft,F=v=>qbFmtInput(+Math.abs(v).toFixed(1)),label=(q,s)=>`<text x="${f(q[0]+12)}" y="${f(q[1]-12)}" class="ds-text ds-live">${s}</text>`;
 if(d.tool==='rect'){const a=P(d.a),b=P(d.b);return `<rect x="${f(Math.min(a[0],b[0]))}" y="${f(Math.min(a[1],b[1]))}" width="${f(Math.abs(a[0]-b[0]))}" height="${f(Math.abs(a[1]-b[1]))}" class="ds-draft"/>${label(b,`${F(d.b[0]-d.a[0])} × ${F(d.b[1]-d.a[1])}`)}`;}
 if(d.tool==='circle'){const a=P(d.a),r=Math.hypot(d.b[0]-d.a[0],d.b[1]-d.a[1]);return `<circle cx="${f(a[0])}" cy="${f(a[1])}" r="${f(r*dsView.k)}" class="ds-draft"/>${label(P(d.b),`Ø ${F(2*r)}`)}`;}
 const pts=d.points.map(P),last=d.points.at(-1),end=d.b?P(d.b):null;
 return `<polyline points="${[...pts,...(end?[end]:[])].map(q=>q.map(f).join(',')).join(' ')}" class="ds-draft"/>${pts.map((q,i)=>`<circle cx="${f(q[0])}" cy="${f(q[1])}" r="${i?3:6}" class="ds-draft-point"/>`).join('')}${end&&last?label(end,`${F(Math.hypot(d.b[0]-last[0],d.b[1]-last[1]))}`):''}`;
}
// Snapping: corners of the other parts first, then their x and y, then the grid.
function dsTargets(skip=null){const out=[skip].flat();return dsParts().flatMap((p,i)=>out.includes(i)||dsPartError(p)||DS_ROUND.includes(p.type)?(!out.includes(i)&&!dsPartError(p)?[[p.x,p.y]]:[]):dsRings(p).flatMap(r=>r.length>40?r.filter((_,k)=>k%4===0):r.flatMap((q,k)=>{const n=r[(k+1)%r.length];return [q,[(q[0]+n[0])/2,(q[1]+n[1])/2]];})));}
function dsNear(values,targets,tol){let best=null;for(const v of values)for(const w of targets){const d=w-v;if(Math.abs(d)<=tol&&(!best||Math.abs(d)<Math.abs(best.d)))best={d,at:w};}return best;}
function dsSnapPoint(p,{from=null,ortho=false,extra=[],skip=null}={}){
 let [x,y]=p;dsGuide=null;
 if(ortho&&from){if(Math.abs(x-from[0])>Math.abs(y-from[1]))y=from[1];else x=from[0];}
 if(!dsSnapOn)return [x,y].map(v=>+v.toFixed(2));
 const targets=[...dsTargets(skip),...extra],tol=8/dsView.k;let hit=null;
 for(const q of targets){const d=Math.hypot(q[0]-x,q[1]-y);if(d<=tol*1.3&&(!hit||d<hit.d)&&!(ortho&&from&&q[0]!==x&&q[1]!==y))hit={d,q};}
 if(hit){dsGuide={x:hit.q[0],y:hit.q[1]};return [...hit.q];}
 const step=dsStep(),ax=dsNear([x],targets.map(q=>q[0]),tol*.75),ay=dsNear([y],targets.map(q=>q[1]),tol*.75);
 dsGuide={x:ax?.at,y:ay?.at};
 return [ax?ax.at:ortho&&from&&x===from[0]?x:Math.round(x/step)*step,ay?ay.at:ortho&&from&&y===from[1]?y:Math.round(y/step)*step].map(dsTidy);
}
function dsSnapMove(index,x,y,skip=index){
 const p=dsParts()[index];dsGuide=null;if(!dsSnapOn)return [+x.toFixed(2),+y.toFixed(2)];
 const own=DS_ROUND.includes(p.type)?[[x,y],[x-p.dims.d/2,y-p.dims.d/2],[x+p.dims.d/2,y+p.dims.d/2]]:dsRings({...p,x,y}).flat(),b=own.reduce((a,q)=>[Math.min(a[0],q[0]),Math.min(a[1],q[1]),Math.max(a[2],q[0]),Math.max(a[3],q[1])],[Infinity,Infinity,-Infinity,-Infinity]);
 const targets=dsTargets(skip),tol=8/dsView.k,step=dsStep();
 const xs=own.length>60?[b[0],b[2]]:own.map(q=>q[0]),ys=own.length>60?[b[1],b[3]]:own.map(q=>q[1]);
 const ax=dsNear([...xs,(b[0]+b[2])/2],targets.map(q=>q[0]),tol),ay=dsNear([...ys,(b[1]+b[3])/2],targets.map(q=>q[1]),tol);
 dsGuide={x:ax?.at,y:ay?.at};
 return [ax?x+ax.d:Math.round(x/step)*step,ay?y+ay.d:Math.round(y/step)*step].map(dsTidy);
}

// --- pointer and keyboard --------------------------------------------------------------
let dsMoving=false;
function dsSetTool(tool){dsTool=tool;dsDraft=null;dsGuide=null;if(tool!=='select')dsSel=null;dsRenderTools();dsRenderSide();dsRenderCanvas();}
function dsFinishPolygon(){
 const pts=dsDraft?.points||[];dsDraft=null;dsGuide=null;
 if(pts.length>=3){const [x,y]=pts[0];dsTool='select';dsAddPart(dsPart('polygon',{x,y,void:dsDrawVoid,points:pts.map(q=>[dsTidy(q[0]-x),dsTidy(q[1]-y)])}));dsRenderTools();}
 else dsRenderCanvas();
}
function dsZoom(factor,at=null){
 if(!dsView)return;const c=$('#ds-canvas'),q=at?dsToMm(at):[dsView.x,dsView.y],k=Math.max(.004,Math.min(60,dsView.k*factor)),r=dsView.k/k;
 dsView={x:q[0]+(dsView.x-q[0])*r,y:q[1]+(dsView.y-q[1])*r,k};dsRenderCanvas();c.focus({preventScroll:true});
}
document.addEventListener('wheel',e=>{if(!e.target.closest?.('#ds-canvas')||e.target.closest('.ds-start'))return;e.preventDefault();dsZoom(Math.exp(-Math.max(-120,Math.min(120,e.deltaY))*.0016),e);},{passive:false});
// Two fingers: zoom and pan. The gesture started by the first one is dropped.
const dsTouches=new Map();let dsDrop=null;
function dsPinch(){
 dsDrop?.();const at=()=>{const [a,b]=[...dsTouches.values()];return {clientX:(a[0]+b[0])/2,clientY:(a[1]+b[1])/2,d:Math.max(20,Math.hypot(a[0]-b[0],a[1]-b[1]))};},first=at(),k=dsView.k,q=dsToMm(first);
 const go=e=>{if(!dsTouches.has(e.pointerId))return;dsTouches.set(e.pointerId,[e.clientX,e.clientY]);if(dsTouches.size<2)return;const now=at();dsView.k=Math.max(.004,Math.min(60,k*now.d/first.d));const p=dsToMm(now);dsView={x:dsView.x+q[0]-p[0],y:dsView.y+q[1]-p[1],k:dsView.k};dsRenderCanvas();};
 const end=()=>{if(dsTouches.size>1)return;removeEventListener('pointermove',go);removeEventListener('pointerup',end);removeEventListener('pointercancel',end);};
 addEventListener('pointermove',go);addEventListener('pointerup',end);addEventListener('pointercancel',end);
}
['pointerup','pointercancel'].forEach(k=>addEventListener(k,e=>dsTouches.delete(e.pointerId),true));
document.addEventListener('pointerdown',e=>{
 const c=e.target.closest?.('#ds-canvas');if(!c||e.target.closest('.ds-start')||e.button===2||!dsView)return;
 if(e.pointerType==='touch'){dsTouches.set(e.pointerId,[e.clientX,e.clientY]);if(dsTouches.size===2){e.preventDefault();dsPinch();return;}if(dsTouches.size>2)return;}
 e.preventDefault();c.focus({preventScroll:true});const start=dsToMm(e);
 if(dsTool==='polygon'&&e.button===0){
  const d=dsDraft||={tool:'polygon',points:[]},first=d.points[0];
  const q=dsSnapPoint(start,{from:d.points.at(-1),ortho:e.shiftKey,extra:d.points});
  if(first&&d.points.length>=3&&Math.hypot(start[0]-first[0],start[1]-first[1])*dsView.k<12){dsFinishPolygon();return;}
  const last=d.points.at(-1);if(!last||last[0]!==q[0]||last[1]!==q[1])d.points.push(q);dsRenderCanvas();return;
 }
 const shape=e.target.closest('[data-ds-shape]'),vertex=e.target.closest('[data-ds-vertex]'),mid=e.target.closest('[data-ds-mid]');
 let move,done=()=>{},undo=()=>{};
 if(['rect','circle'].includes(dsTool)&&e.button===0){
  const a=dsSnapPoint(start);dsDraft={tool:dsTool,a,b:a};
  move=ev=>{dsDraft.b=dsSnapPoint(dsToMm(ev));};
  done=()=>{const {tool,a,b}=dsDraft;dsDraft=null;const w=Math.abs(a[0]-b[0]),h=Math.abs(a[1]-b[1]),r=Math.hypot(a[0]-b[0],a[1]-b[1]);
   if(tool==='rect'&&w*dsView.k>2&&h*dsView.k>2)dsTool='select',dsAddPart(dsPart('rect',{x:dsTidy((a[0]+b[0])/2),y:Math.min(a[1],b[1]),void:dsDrawVoid,dims:{b:dsTidy(w),h:dsTidy(h)}}));
   else if(tool==='circle'&&r*dsView.k>2)dsTool='select',dsAddPart(dsPart('circle',{x:a[0],y:a[1],void:dsDrawVoid,dims:{d:+(2*r).toFixed(1)}}));
   dsRenderTools();};
 }else if((vertex||mid)&&e.button===0){
  const p=dsParts()[dsSel];let k=Number((vertex||mid).dataset[vertex?'dsVertex':'dsMid']);const pts=p.points.map(q=>dsPlace(p,q));
  if(mid){const n=pts[(k+1)%pts.length];pts.splice(++k,0,[(pts[k-1][0]+n[0])/2,(pts[k-1][1]+n[1])/2]);}
  const others=pts.filter((_,i)=>i!==k);dsMoving=true;
  move=ev=>{pts[k]=dsSnapPoint(dsToMm(ev),{extra:others,skip:dsSel});dsSetPoints(p,pts);};done=()=>dsCommit();
 }else if(shape&&dsTool==='select'&&e.button===0){
  const i=Number(shape.dataset.dsShape),p=dsParts()[i],x=p.x,y=p.y,px=[e.clientX,e.clientY],add=dsAdding(e),chosen=dsSelected().includes(i);if(!add&&!chosen){dsSelect([i]);dsRenderSide();dsRenderCanvas();}
  // A selected part takes the whole selection along.
  const list=chosen?dsSelected():[i],from=list.map(k=>[dsParts()[k],dsParts()[k].x,dsParts()[k].y]);let moved=false;
  move=ev=>{if(!moved&&Math.hypot(ev.clientX-px[0],ev.clientY-px[1])<(ev.pointerType==='touch'?8:4))return;moved=dsMoving=true;const q=dsToMm(ev),[nx,ny]=dsSnapMove(i,x+q[0]-start[0],y+q[1]-start[1],list);for(const [o,ox,oy] of from){o.x=dsTidy(ox+nx-x);o.y=dsTidy(oy+ny-y);}};
  undo=()=>{for(const [o,ox,oy] of from){o.x=ox;o.y=oy;}};
  done=()=>{if(moved)dsCommit();else if(add||list.length>1){if(add)dsPick(i,true);else dsSelect([i]);dsRenderSide();}};
 }else{
  // Background: pan; a simple click clears the selection.
  const v={...dsView},px=[e.clientX,e.clientY];let moved=false;
  move=ev=>{const dx=ev.clientX-px[0],dy=ev.clientY-px[1];if(!moved&&Math.hypot(dx,dy)<4)return;moved=true;dsView={x:v.x-dx/v.k,y:v.y+dy/v.k,k:v.k};};
  done=()=>{if(!moved&&dsSel!==null&&!dsAdding(e)){dsSel=null;dsRenderSide();}};
 }
 let frame=0;const go=ev=>{move(ev);if(!frame)frame=requestAnimationFrame(()=>{frame=0;dsRenderCanvas();});};
 const end=()=>{removeEventListener('pointermove',go);removeEventListener('pointerup',end);removeEventListener('pointercancel',end);dsDrop=null;dsMoving=false;dsGuide=null;done();dsRenderCanvas();};
 dsDrop=()=>{undo();dsDraft=null;done=()=>{};end();};
 addEventListener('pointermove',go);addEventListener('pointerup',end);addEventListener('pointercancel',end);
});
document.addEventListener('pointermove',e=>{
 const c=e.target.closest?.('#ds-canvas');if(!c||!dsView)return;let q=dsToMm(e);
 if(!e.buttons&&dsTool==='polygon'){q=dsSnapPoint(q,{from:dsDraft?.points.at(-1),ortho:e.shiftKey,extra:dsDraft?.points||[]});if(dsDraft)dsDraft.b=q;dsRenderCanvas();}
 $('#ds-coords').textContent=`x ${fmt(q[0],1)} · y ${fmt(q[1],1)} mm`;
});
document.addEventListener('dblclick',e=>{if(e.target.closest?.('#ds-canvas')&&dsTool==='polygon')dsFinishPolygon();});
function dsSetPoints(p,pts){const [x,y]=pts[0];Object.assign(p,{x:dsTidy(x),y:dsTidy(y),rotation:0,mirror:false,points:pts.map(q=>[dsTidy(q[0]-x),dsTidy(q[1]-y)])});}
function dsOnTop(){if($('#designer-dialog')?.classList.contains('ds-sheet'))return true;const open=$$('dialog.qb-float[open]').sort((a,b)=>Number(b.style.zIndex||0)-Number(a.style.zIndex||0));return open[0]?.id==='designer-dialog'&&!$('dialog[open]:not(.qb-float)');}
document.addEventListener('keydown',e=>{
 if(!dsOpenNow()||!dsOnTop())return;const a=document.activeElement,typing=a&&(a.tagName==='TEXTAREA'||a.tagName==='SELECT'||(a.tagName==='INPUT'&&a.type!=='checkbox')),stop=()=>{e.preventDefault();e.stopImmediatePropagation();};
 if(e.key==='Escape'){
  // One step back at a time: drawing, tool, selection, then the window.
  if(dsDraft){stop();dsDraft=null;dsRenderCanvas();}else if(dsTool!=='select'){stop();dsSetTool('select');}else if(dsSel!==null&&!typing){stop();dsSel=null;dsRenderSide();dsRenderCanvas();}
  return;
 }
 if(typing||e.ctrlKey&&e.key.toLowerCase()!=='d'||e.metaKey||e.altKey)return;
 if(dsDraft?.points){if(e.key==='Enter'){stop();dsFinishPolygon();}else if(e.key==='Backspace'){stop();dsDraft.points.pop();if(!dsDraft.points.length)dsDraft=null;dsRenderCanvas();}return;}
 const p=dsParts()[dsSel];if(!p)return;
 if(e.key==='Delete'||e.key==='Backspace'){stop();dsDo('delete');}
 else if(e.ctrlKey){stop();dsDo('duplicate');}
 else if(e.key.startsWith('Arrow')&&(a===document.body||a?.id==='ds-canvas')){stop();const s=dsSnapOn?dsStep():1,k=e.shiftKey?5:1;for(const i of dsSelected())dsShift(dsParts()[i],({ArrowLeft:-1,ArrowRight:1}[e.key]||0)*s*k,({ArrowDown:-1,ArrowUp:1}[e.key]||0)*s*k);dsCommit();}
},true);

// --- buttons and fields -------------------------------------------------------------------
function dsDo(what){
 const parts=dsParts(),p=parts[dsSel];
 if(what==='undo'||what==='redo'){dsDraft=null;qbHistGo(what==='undo'?-1:1);return;}
 if(what==='fit'){dsView=null;dsRenderCanvas();return;}
 if(what==='in'||what==='out'){dsZoom(what==='in'?1.3:1/1.3);return;}
 if(what==='new'){if(dsList().length>=20){dsSay(t('dsLimit'));return;}dsList().push({name:dsFreeName(t('dsSection')),parts:[]});dsIndex=dsList().length-1;dsSel=null;dsView=null;dsCommit();dsRenderTools();return;}
 if(what==='copy-section'){const s=dsCurrent();if(!s)return;if(dsList().length>=20){dsSay(t('dsLimit'));return;}dsList().push({...clone(s),name:dsFreeName(s.name)});dsIndex=dsList().length-1;dsSel=null;dsNote='';dsCommit();dsRenderTools();$('#ds-name')?.select();return;}
 if(what==='mesh-auto'){if(dsCurrent())dsCurrent().mesh_size=null;dsCommit({side:false});dsRenderTools();return;}
 if(what==='slab-free'){if(dsCurrent())dsCurrent().slab=null;dsCommit();return;}
 if(what==='remove'){dsList().splice(dsIndex,1);dsIndex=Math.max(0,dsIndex-1);dsSel=null;dsView=null;dsCommit();dsRenderTools();return;}
 if(!p)return;
 const sel=dsSelected();
 if(what==='delete'){for(const i of [...sel].sort((a,b)=>b-a))parts.splice(i,1);dsSel=null;}
 else if(['duplicate','flip'].includes(what)){
  if(parts.length+sel.length>60){dsSay(t('dsLimit'));return;}
  const b=dsBounds(),s=dsStep()*2,from=parts.length;
  for(const i of sel){
   const p=parts[i],q=clone(p);
   // The mirrored copy uses the vertical axis of the whole drawing.
   if(what==='flip'){q.x=dsTidy(b[0]+b[2]-p.x);q.mirror=!p.mirror;q.rotation=dsTurn(-p.rotation);}else dsShift(q,s,s);
   parts.push(q);
  }
  dsSelect(sel.map((_,k)=>from+k));
 }else if(what==='front'||what==='back'){const j=dsSel+(what==='front'?1:-1);if(j<0||j>=parts.length)return;[parts[dsSel],parts[j]]=[parts[j],parts[dsSel]];dsSel=j;}
 else if(what==='explode'){const list=dsExplode(p);if(!list||parts.length+list.length>60)return;parts.splice(dsSel,1,...list);dsSel=null;}
 else if(what==='polygon'){const q=dsToPolygon(p);if(q)parts[dsSel]=q;}
 dsCommit();
}
// --- export to the bridge ---------------------------------------------------------------
const dsExportNow=()=>{const x=dsToBridge(dsParts()),g=dsWhat==='whole'&&x.girders.length>1?null:x.girders[Number(dsWhat)]||x.girders[0]||null;return {...x,girder:g};};
function dsCanHelp(){
 if(!dsParts().length||dsProblem())return '';const {girder,reason}=dsExportNow();if(!girder)return t(reason==='slab'?'dsCan_dalle':'dsCan_shape');
 return `${t(girder.fields.built_up?'dsCan_riveted':'dsCan_girder')}${girder.slab?` ${t('dsCan_slab')}`:''}`;
}
function dsRenderExport(){
 const box=$('#ds-export');if(!box)return;const {girders}=dsExportNow(),d=dsData,off=!d||!!d.error||!!dsProblem();if(dsWhere!=='new'&&!model.sections[dsWhere])dsWhere='new';
 if(dsWhat!=='whole'&&!girders[dsWhat])dsWhat='0';
 box.innerHTML=`${girders.length>1?`<select id="ds-what" aria-label="${t('dsUseWhat')}" title="${t('dsUseWhat')}">${girders.map((_,i)=>`<option value="${i}" ${dsWhat===String(i)?'selected':''}>${dsFill('dsUseGirder',{n:i+1})}</option>`).join('')}<option value="whole" ${dsWhat==='whole'?'selected':''}>${t('dsUseWhole')}</option></select>`:''}<select id="ds-where" aria-label="${t('dsUseWhere')}" title="${t('dsUseWhere')}"><option value="new">${t('dsUseNew')}</option>${model.sections.map((q,i)=>`<option value="${i}" ${dsWhere===String(i)?'selected':''}>${esc(dsFill('dsUseReplace',{name:q.name}))}</option>`).join('')}</select><button type="button" id="ds-use" ${off?'disabled':''}>${t(dsWhere==='new'?'dsUse':'dsReplace')}</button>`;
}
function dsUseInBridge(){
 const d=dsData,s=dsCurrent();if(!d||d.error||!s||dsProblem())return;const old=dsWhere==='new'?null:model.sections[dsWhere];if(!old&&model.sections.length>=20){dsSay(t('dsLimit'));return;}
 const {girder,girders}=dsExportNow(),base=clone(old||model.sections.findLast?.(q=>q.kind==='girder')||model.sections.find(q=>q.kind==='girder')||model.sections.at(-1));
 const many=girders.length>1&&girder,name=old?old.name:(many?`${s.name} · ${dsFill('dsUseGirder',{n:girders.indexOf(girder)+1}).split(' ').slice(0,2).join(' ')}`:s.name).slice(0,60),notes=[dsFill(old?'dsDone_old':'dsDone_new',{name:esc(name)})];let out;
 if(girder){
  // Fy, bars and f′c come from the replaced section, else from a girder of the project.
  const slab=girder.slab,comp={...spDefaults(),...base.composite,enabled:!!slab||!!(old&&old.kind==='girder'&&old.composite?.enabled)};
  if(slab){Object.assign(comp,{slab_thickness:slab.t,haunch:slab.haunch,effective_width:slab.width});const room=slab.t-comp.cover_top-comp.cover_bottom;if(room<45)comp.cover_top=comp.cover_bottom=Math.max(0,Math.floor((slab.t-45)/2));}
  const keep=old&&old.kind==='girder';
  out={...base,...girder.fields,name,kind:'girder',E:girder.E/1000,composite:comp,...(keep?{}:{stiffness_input:'EI',inertia_source:'steel',inertia_modifier:1})};
  notes.push(dsFill('dsDone_fy',{fy:fmt(comp.fy,0)}));if(slab)notes.push(dsFill('dsDone_slab',{b:fmt(slab.width,0),fc:fmt(comp.fc,0)}));if(girder.fillet)notes.push(t('dsDone_fillet'));
 }else{
  const E=d.Eref/1000,I=+(d.Ix/1e12).toPrecision(8);
  out={...base,name,kind:'ei',stiffness_input:'modulus',E,I_direct:I,EI:E*1e6*I,composite:null,built_up:null,inertia_source:'steel',inertia_modifier:1};notes.push(dsFill('dsDone_ei',{w:fmt(d.weight,2)}));
 }
 if(old)model.sections[dsWhere]=out;else model.sections.push(out);
 inputPanel='sections';$$('[data-panel]').forEach(el=>el.classList.toggle('active',el.dataset.panel===inputPanel));renderInputs();changed();
 dsSay(notes.join(' '));dsRenderExport();
}
function dsRows(){
 const d=dsData,[l,b]=d.box,[gx,gy]=d.centroid,rows=[];const add=(group,sym,label,value,unit,digits)=>rows.push({group,sym,label,value,unit,digits});
 const G='dsGeometry',E='dsElastic',Z='dsPlastic',T='dsTorsion',V='dsShear';
 add(G,'A',t(d.composite?'dsR_Atr':'dsR_A'),d.A,'mm²');if(d.composite)add(G,'A<sub>g</sub>',t('dsR_Ag'),d.A_gross,'mm²');
 add(G,'x̄',t('dsR_xbar'),gx-l,'mm',1);add(G,'ȳ',t('dsR_ybar'),gy-b,'mm',1);add(G,'w',t('dsR_w'),d.weight,'kN/m',2);add(G,'p',t('dsR_per'),d.perimeter/1000,'m',2);
 add(E,'I<sub>x</sub>','',d.Ix,'mm⁴');add(E,'I<sub>y</sub>','',d.Iy,'mm⁴');
 if(Math.abs(d.Ixy)>1e-6*(d.Ix+d.Iy)){add(E,'I<sub>xy</sub>','',d.Ixy,'mm⁴');add(E,'I<sub>1</sub>',t('dsR_I1'),d.I1,'mm⁴');add(E,'I<sub>2</sub>',t('dsR_I2'),d.I2,'mm⁴');add(E,'α',t('dsR_angle'),d.angle,'°',2);}
 add(E,'S<sub>x</sub>',t('dsR_top'),d.Sx_top,'mm³');add(E,'S<sub>x</sub>',t('dsR_bottom'),d.Sx_bottom,'mm³');
 if(Math.abs(d.Sy_left-d.Sy_right)<1e-6*d.Sy_left)add(E,'S<sub>y</sub>','',d.Sy_left,'mm³');else{add(E,'S<sub>y</sub>',t('dsR_left'),d.Sy_left,'mm³');add(E,'S<sub>y</sub>',t('dsR_right'),d.Sy_right,'mm³');}
 add(E,'r<sub>x</sub>','',d.rx,'mm',1);add(E,'r<sub>y</sub>','',d.ry,'mm',1);
 if(d.Zx!==undefined){add(Z,'Z<sub>x</sub>','',d.Zx,'mm³');add(Z,'Z<sub>y</sub>','',d.Zy,'mm³');add(Z,'y<sub>p</sub>',t('dsR_pna'),d.plastic_axes[1]-b,'mm',1);}
 if(d.J!==undefined)add(T,'J',t('dsR_J'),d.J,'mm⁴');
 if(d.J_loose)add(T,'J',t('dsR_Jloose'),d.J_loose,'mm⁴');
 if(d.J!==undefined){
  const [cx,cy]=d.shear_centre;add(T,'C<sub>w</sub>',t('dsR_Cw'),d.Cw,'mm⁶');add(T,'x<sub>C</sub>',`${t('dsR_C')} ${t('dsR_xbar')}`,cx-l,'mm',1);add(T,'y<sub>C</sub>',`${t('dsR_C')} ${t('dsR_ybar')}`,cy-b,'mm',1);add(T,'x<sub>0</sub>',t('dsR_CG'),d.ex,'mm',1);add(T,'y<sub>0</sub>',t('dsR_CG'),d.ey,'mm',1);
  add(V,'A<sub>vx</sub>',t('dsR_Av'),d.Avx,'mm²');add(V,'A<sub>vy</sub>',t('dsR_Av'),d.Avy,'mm²');add(V,'β<sub>x</sub>',t('dsR_beta'),d.beta_x,'mm',1);add(V,'β<sub>y</sub>',t('dsR_betay'),d.beta_y,'mm',1);
 }
 return rows;
}
const dsMeshError=error=>{const m=/drawn\.mesh:([\d.]+)/.exec(typeof error==='string'?error:JSON.stringify(error));return m?dsFill('dsMeshFine',{s:qbFmtInput(+m[1])}):null;};
function dsMeshInfo(){
 const box=$('#ds-mesh-info'),m=dsData?.mesh,own=dsCurrent()?.mesh_size,size=v=>fmt(v,v<10?1:0);if(!box)return;
 box.textContent=!m?'':own?`${dsFill('dsMeshInfo',{n:fmt(m.elements,0),s:size(m.size_mm)})} (${dsFill('dsMeshRec',{s:size(m.auto_size_mm)})})`:dsFill('dsMeshInfoAuto',{n:fmt(m.elements,0),s:size(m.size_mm)});
 const auto=$('#ds-mesh-auto');if(auto)auto.hidden=!own;
}
function dsRenderResults(){
 const box=$('#ds-results');if(!box)return;box.classList.remove('stale');const d=dsData,problem=dsProblem();
 if($('#ds-export')&&!$('#ds-export').contains(document.activeElement))dsRenderExport();else if($('#ds-use'))$('#ds-use').disabled=!d||!!d.error||!!problem;if($('#ds-note'))dsSay(dsNote);dsMeshInfo();
 if(!dsParts().length){box.innerHTML=`<h3>${t('dsResults')}</h3><p class="help">${t('dsNoParts')}</p>`;return;}
 if(problem||d?.error){box.innerHTML=`<h3>${t('dsResults')}</h3><p class="axle-warning">⚠ ${problem||dsMeshError(d.error)||t('dsFailed')}</p>`;return;}
 if(!d){box.innerHTML=`<h3>${t('dsResults')}</h3><p class="help">${t('axleComputing')}</p>`;return;}
 const rows=dsRows();let h=`<div class="ds-results-head"><h3>${t('dsResults')}</h3><button type="button" id="ds-copy">${t('dsCopy')}</button></div>`,group='';
 if(d.composite)h+=`<p class="note">${dsFill('dsComposite',{E:fmt(d.Eref,0)})}</p>`;
 if(d.pieces>1)h+=`<p class="axle-warning">⚠ ${dsFill('dsApart',{n:d.pieces})}</p>`;
 h+='<table class="sp-table ds-table"><tbody>';
 for(const r of rows){
  if(r.group!==group){group=r.group;h+=`<tr class="ds-group"><th colspan="2">${t(group)}</th></tr>`;}
  h+=`<tr><th><b>${r.sym}</b>${r.label?` <small>${r.label}</small>`:''}</th><td>${r.digits===undefined?spSci(r.value,r.unit):`${fmt(r.value,r.digits)} <small>${r.unit}</small>`}</td></tr>`;
 }
 h+='</tbody></table>';if(d.composite&&d.J!==undefined&&dsToBridge(dsParts()).girders.length>1)h+=`<p class="help">${t('dsSlabNote')}</p>`;else if(d.J_loose&&d.J!==undefined)h+=`<p class="help">${t('dsBuiltUp')}</p>`;
 box.innerHTML=h;
}
async function dsCopy(){
 const plain=s=>s.replace(/<[^>]+>/g,''),sep=lang==='fr'?',':'.',text=dsRows().map(r=>[plain(r.sym),plain(r.label),String(+r.value.toPrecision(8)).replace('.',sep),r.unit].join('\t')).join('\n');
 try{await navigator.clipboard.writeText(text);}catch{const a=document.createElement('textarea');a.value=text;$('#designer-dialog').append(a);a.select();document.execCommand('copy');a.remove();}
 const b=$('#ds-copy');if(b){b.textContent=t('dsCopied');setTimeout(()=>{if(b.isConnected)b.textContent=t('dsCopy');},1600);}
}
document.addEventListener('click',e=>{
 if(e.target.closest('[data-designer-open]')){openDesigner();return;}
 if(!e.target.closest('#designer-dialog'))return;const at=k=>e.target.closest(`[data-ds-${k}]`);let b;
 if(e.target.closest('[data-ds-close]')){dsClose();return;}
 if(b=at('example')){dsUseExample(b.dataset.dsExample);return;}
 if(b=at('add')){dsAddType(b.dataset.dsAdd);return;}
 if(b=at('tool')){dsSetTool(b.dataset.dsTool);return;}
 if(b=at('align')){const {moving,refs}=dsArrangeSet();if(moving.length&&!dsProblem()){dsAlignParts(dsParts(),moving,refs,b.dataset.dsAlign);dsCommit();}return;}
 if(b=at('glue')){const {moving,refs}=dsArrangeSet();if(moving.length&&!dsProblem()){dsGlueParts(dsParts(),moving,refs,b.dataset.dsGlue,dsCentreOn);dsCommit();if(!dsInView()){dsView=null;dsRenderCanvas();}}return;}
 if(b=at('part')){dsPick(Number(b.dataset.dsPart),dsAdding(e));dsRenderSide();dsRenderCanvas();return;}
 if(b=at('do')){dsDo(b.dataset.dsDo);return;}
 if(e.target.closest('#ds-use')){dsUseInBridge();return;}
 if(e.target.closest('#ds-copy'))dsCopy();
});
document.addEventListener('input',e=>{
 const el=e.target;if(!el.closest?.('#designer-dialog'))return;const p=dsParts()[dsSel];
 if(el.id==='ds-name'){const s=dsCurrent();if(s){s.name=el.value.slice(0,60);updateProjectState();dsSeen=dsSignature();const o=$('#ds-section')?.selectedOptions[0];if(o)o.textContent=s.name;}return;}
 if(el.id==='ds-mesh-size'){const cur=dsCurrent(),v=el.value.trim()?qbParse(el.value):null,bad=el.value.trim()&&!(v>=.1&&v<=1e5);el.setAttribute('aria-invalid',String(!!bad));if(!cur||bad)return;cur.mesh_size=v;updateProjectState();dsSeen=dsSignature();dsRequest(450);return;}
 if(el.dataset.dsSlab&&dsCurrent()?.slab){const v=numValue(el),k=el.dataset.dsSlab;if(!el.validity.valid||!Number.isFinite(v)||k==='n'&&!Number.isInteger(v))return;dsCurrent().slab[k]=v;dsSlabApply();updateProjectState();dsSeen=dsSignature();if(!dsInView())dsView=null;dsRenderCanvas();dsRequest(300);return;}
 if(el.dataset.ds&&p){
  const v=numValue(el);if(!el.validity.valid||!Number.isFinite(v))return;const [a,k]=el.dataset.ds.split('.');if(k)p[a][k]=v;else p[a]=v;
  if(k&&dsCurrent().slab&&dsSlabGirders().some(([q])=>q===p)&&!dsPartError(p))dsSlabApply(p);
  updateProjectState();dsSeen=dsSignature();const small=$(`#ds-side [data-ds-part="${dsSel}"] small`);if(small)small.textContent=dsPartSize(p);dsRenderCanvas();dsRequest(260);
 }
});
document.addEventListener('change',e=>{
 const el=e.target;if(!el.closest?.('#designer-dialog'))return;const p=dsParts()[dsSel];
 if(el.id==='ds-section'){dsIndex=Number(el.value);dsSel=null;dsView=null;dsNote='';dsRenderSide();dsRenderTools();dsRenderCanvas();dsRequest(0);}
 else if(el.id==='ds-from-bridge'){const q=model.sections[el.value];if(!q||el.value==='')return;if(dsList().length>=20){dsSay(t('dsLimit'));return;}const cur=dsCurrent(),made={name:dsFreeName(q.name),parts:dsFromBridge(q),slab:null};if(cur&&!cur.parts.length)Object.assign(cur,made);else{dsList().push(made);dsIndex=dsList().length-1;}dsWhere=el.value;dsSel=null;dsView=null;dsNote='';dsCommit();dsRenderTools();}
 else if(el.id==='ds-multi'){dsMultiOn=el.checked;}
 else if(el.id==='ds-ref'){dsRef=el.value==='rest'?'rest':Number(el.value);dsRenderSide();dsRenderCanvas();}
 else if(el.id==='ds-centre')dsCentreOn=el.checked;
 else if(el.id==='ds-where'){dsWhere=el.value;dsNote='';dsRenderExport();dsSay('');}
 else if(el.id==='ds-what'){dsWhat=el.value;dsNote='';dsRenderExport();dsSay('');}
 else if(el.dataset.dsSlab)dsCommit();
 else if(el.id==='ds-spacings'){
  const s=dsCurrent().slab,list=el.value.split(/[;\s]+/).filter(Boolean).map(v=>qbParse(v)),ok=list.length&&list.length<=11&&list.every(v=>Number.isFinite(v)&&v>=50&&v<=20000);el.setCustomValidity(ok?'':t('dsSl_spacingBad'));if(!ok){el.reportValidity();return;}
  s.spacings=list;if(list.length>s.n-1)s.n=list.length+1;dsSlabApply();dsView=null;dsCommit();
 }
 else if(el.id==='ds-same'){dsCurrent().slab.same=el.checked;dsSlabApply();dsCommit();}
 else if(el.dataset.dsShapeOf!==undefined){if(!el.value)return;const g=dsShapeFrom(el.value),row=dsSlabGirders()[Number(el.dataset.dsShapeOf)]?.[0];if(!row)return;Object.assign(row,{type:g.type,dims:clone(g.dims),material:g.material,E:g.E});dsSlabApply(row);dsView=null;dsCommit();}
 else if(el.id==='ds-grid'){dsGrid=el.value==='auto'?'auto':Number(el.value);dsRenderCanvas();}
 else if(el.id==='ds-snap')dsSnapOn=el.checked;
 else if(el.id==='ds-mesh'){dsShowMesh=el.checked;dsRenderCanvas();}
 else if(el.id==='ds-void')dsDrawVoid=el.checked;
 else if(!p)return;
 else if(el.dataset.dsFlag){p[el.dataset.dsFlag]=el.checked;dsCommit();}
 else if(el.id==='ds-material'){Object.assign(p,{material:el.value,...DS_MATERIALS[el.value]});dsCommit();}
 else if(el.id==='ds-points'){const pts=dsReadPoints(el.value);el.setCustomValidity(pts?'':t('dsPointsBad'));if(pts){dsSetPoints(p,pts);dsCommit();}else el.reportValidity();}
 else if(el.dataset.ds==='E'&&p.material!=='concrete'&&p.E!==DS_MATERIALS[p.material].E&&p.material!=='custom'){p.material='custom';dsCommit();}
});
// Undo, another project or another language: the open window follows the model.
{const f=updateProjectState;updateProjectState=function(){const r=f.apply(this,arguments);if(dsOpenNow()&&!dsMoving&&dsSignature()!==dsSeen)setTimeout(()=>{if(!dsOpenNow()||dsSignature()===dsSeen)return;dsSeen=dsSignature();dsIndex=Math.max(0,Math.min(dsIndex,dsList().length-1));if(!dsParts()[dsSel])dsSel=null;dsRenderSide();dsRenderCanvas();dsRequest(0);},0);return r;};}
{const f=translate;translate=function(){const r=f.apply(this,arguments);dsNote='';if(dsOpenNow())dsRenderAll();return r;};}
// Entry point: top of the Sections tab.
{const f=renderInputs;renderInputs=function(){const r=f.apply(this,arguments);if(model&&inputPanel==='sections'&&!$('#input-content [data-designer-open]')){const n=dsList().length;$('#input-content').insertAdjacentHTML('afterbegin',`<button type="button" class="sp-open-main ds-open" data-designer-open><span class="sp-ico" aria-hidden="true">✎</span><span class="sp-txt"><b>${t('dsOpen')}${n?` · ${n}`:''}</b><small>${t('dsOpenSub')}</small></span><span class="sp-go" aria-hidden="true">↗</span></button>`);}return r;};}
// Touch: when the panel is redrawn under the finger (field left, end of an
// analysis), the browser may drop the click; the tap still opens the window.
{let tap=null;
 document.addEventListener('click',e=>{if(e.target.closest?.('[data-designer-open]'))tap=null;},true);
 document.addEventListener('pointerdown',e=>{tap=e.pointerType!=='mouse'&&e.target.closest?.('[data-designer-open]')?{x:e.clientX,y:e.clientY,at:Date.now()}:null;},true);
 document.addEventListener('pointercancel',()=>{tap=null;},true);
 document.addEventListener('pointerup',e=>{const was=tap;if(!was||Math.hypot(e.clientX-was.x,e.clientY-was.y)>12||Date.now()-was.at>800)return;setTimeout(()=>{if(tap===was&&!dsOpenNow())openDesigner();},450);},true);}
