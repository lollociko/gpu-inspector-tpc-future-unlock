/* Local unit checks of report code with a minimal DOM. No browser or network. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const {test} = require('node:test');
const root = path.join(__dirname, '..');
const template = fs.readFileSync(path.join(root, 'report_template.html'), 'utf8');
const code = [...template.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(match => match[1]).join('\n');
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const fixture = JSON.parse(execFileSync(python, ['gpu_inspector.py', '--demo'], {cwd:root, encoding:'utf8'}));

class Element {
  constructor(){this.children=[];this.attributes={};this.handlers={};this.dataset={};this.style={};this.textContent='';this.hidden=false;this.className='';this.classList={toggle:(name,on)=>{let names=this.className.split(' ').filter(Boolean).filter(item=>item!==name);if(on)names.push(name);this.className=names.join(' ');}};}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=[...nodes];}
  setAttribute(name,value){this.attributes[name]=value;}
  addEventListener(name,fn){this.handlers[name]=fn;}
  click(){if(this.handlers.click)this.handlers.click();}
  remove(){}
}
function render(data){
  const elements={};
  for(const match of template.matchAll(/id="([^"]+)"/g))elements[match[1]]=new Element();
  const localized=[...template.matchAll(/<[^>]*data-i18n="([^"]+)"[^>]*>/g)].map(match=>{const id=match[0].match(/id="([^"]+)"/);const el=id?elements[id[1]]:new Element();el.dataset.i18n=match[1];return el;});
  elements['report-data'].textContent=JSON.stringify(data);
  const flatten=node=>[node,...node.children.flatMap(flatten)];
  const document={documentElement:{lang:'it'},body:new Element(),
    getElementById:id=>{assert.ok(elements[id],`Unknown element ${id}`);return elements[id];},
    createElement:()=>new Element(),
    querySelectorAll:query=>query==='[data-i18n]'?localized:query==='.sm'?Object.values(elements).flatMap(flatten).filter(node=>node.className.split(' ').includes('sm')):[]};
  let downloads=0,prints=0;
  const context={document,Intl,JSON,Math,String,Blob,setTimeout:fn=>fn(),window:{print:()=>prints++},URL:{createObjectURL:()=>{downloads++;return 'blob:unit-test';},revokeObjectURL:()=>{}}};
  vm.runInNewContext(code,context,{timeout:5000});
  return {elements,context,downloads:()=>downloads,prints:()=>prints};
}
test('48 green SM groups, two separated red groups and 6400 count dots',()=>{
  const {elements:e}=render(fixture);
  assert.equal(e['active-grid'].children.length,48);
  assert.equal(e['off-grid'].children.length,2);
  const groups=[...e['active-grid'].children,...e['off-grid'].children];
  assert.equal(groups.reduce((sum,node)=>sum+node.children[2].children.length,0),6400);
  assert.match(e.potential.textContent,/4,17%/);
  assert.match(e['map-title'].textContent,/Schema/);
  assert.equal(e.demo.hidden,false);
  assert.equal(e['view-cores'].attributes['aria-pressed'],'true');
  assert.ok(e.diagram.className.includes('show-cores'));
  assert.equal(e['off-zone-total'].textContent,'256 CUDA');
  assert.equal(e['off-grid'].children.reduce((sum,node)=>sum+node.children[2].children.length,0),256);
});
test('view, language, selection, JSON and print controls execute locally',()=>{
  const ui=render(fixture), e=ui.elements;
  e['view-cores'].click();assert.equal(e['view-cores'].attributes['aria-pressed'],'true');
  assert.ok(e.diagram.className.includes('show-cores'));
  e['off-grid'].children[0].click();assert.match(e.selection.textContent,/sconosciuti/);
  e.language.value='en';e.language.handlers.change();assert.equal(ui.context.document.documentElement.lang,'en');
  assert.match(e['map-title'].textContent,/configuration/);
  e.download.click();assert.equal(ui.downloads(),1);
  e.print.click();assert.equal(ui.prints(),1);
});
test('OFF cores remain present when switching to the SM view',()=>{
  const {elements:e}=render(fixture);
  e['view-sm'].click();
  assert.equal(e['view-sm'].attributes['aria-pressed'],'true');
  assert.equal(e['off-zone-total'].textContent,'256 CUDA');
  assert.equal(e['off-grid'].children.length,2);
  assert.equal(e['off-grid'].children.reduce((sum,node)=>sum+node.children[2].children.length,0),256);
  assert.match(template,/\.offgrid \.dots\{display:grid!important\}/);
  assert.match(template,/grid-template-areas:"off" "active"/);
});
test('unknown comparison never draws invented red groups',()=>{
  const data=structuredClone(fixture);
  data.configuration.comparison_valid=false;
  data.configuration.sm.not_enabled=null;
  data.configuration.sm.documented_total=null;
  data.configuration.cuda_cores.not_enabled=null;
  data.configuration.cuda_cores.documented_total=null;
  data.configuration.cores_per_sm=null;
  data.potential.additional_core_percentage=null;
  const {elements:e}=render(data);
  assert.equal(e.bar.hidden,true);
  assert.equal(e['off-grid'].children.length,1);
  assert.equal(e['off-grid'].children[0].textContent,'Sconosciuto');
  assert.match(e.selection.textContent,/Nessun gruppo rosso/);
});
test('author and conditional total are visible without an activation button',()=>{
  const {elements:e}=render(fixture);
  assert.equal(e['author-credit'].textContent,'lollociko');
  assert.equal(e['conditional-total'].textContent.replace(/[.,]/g,''),'6400 CUDA');
  assert.doesNotMatch(template,/<button[^>]*activation-button/);
  assert.match(e['potential-explanation'].textContent,/fossero riattivabili e funzionanti/);
});
test('runtime SM IDs remain diagnostic samples, not physical OFF locations',()=>{
  const data=structuredClone(fixture);
  data.compute_test={status:'passed',values_checked:4,rounds_per_thread:128,mismatches:0,runtime_sm_ids:[0,2,47],median_kernel_ms:0.1};
  const {elements:e}=render(data);
  assert.equal(e['sm-id-details'].hidden,false);
  assert.equal(e['logical-sm-ids'].textContent,'0, 2, 47');
  assert.equal(data.topology.off_positions,null);
});
test('Traditional Chinese can be selected without changing measured values',()=>{
  const ui=render(fixture), e=ui.elements;
  e.language.value='zh-Hant';e.language.handlers.change();
  assert.equal(ui.context.document.documentElement.lang,'zh-Hant');
  assert.equal(e['map-title'].textContent,'CUDA 配置數量示意');
  assert.equal(e['active-cores'].textContent,'6,144');
  assert.equal(e['off-cores'].textContent,'256');
});

test('AMD shows OpenCL units without fabricated CUDA, physical CU/WGP or OFF counts',()=>{
  const data=structuredClone(fixture);
  data.device.vendor='amd';data.device.name='AMD Radeon (simulated)';data.device.chip=null;
  data.device.opencl_version='OpenCL DEMO';
  data.configuration.sm={active:null,documented_total:null,not_enabled:null};
  data.configuration.cuda_cores={active:null,documented_total:null,not_enabled:null};
  data.configuration.compute_units={active:32,documented_total:null,not_enabled:null};
  data.configuration.cores_per_sm=null;data.configuration.comparison_valid=false;
  data.configuration.product_reference_cuda_cores=null;
  data.potential.additional_core_percentage=null;data.compute_test={status:'unsupported'};
  data.sources={opencl_device_info:'https://registry.khronos.org/OpenCL/'};
  const ui=render(data),e=ui.elements;
  assert.equal(e['active-cores'].textContent,'32');
  assert.equal(e['off-cores'].textContent,'Sconosciuto');
  assert.equal(e['active-grid'].children.length,32);
  assert.equal(e['active-grid'].children[0].children[1].textContent,'1 OpenCL CU');
  assert.equal(e['view-cores'].hidden,true);assert.equal(e['source-cuda'].hidden,true);
  assert.match(e['map-title'].textContent,/OpenCL AMD/);
  assert.equal(e['off-grid'].children[0].textContent,'Sconosciuto');
  e.language.value='zh-Hant';e.language.handlers.change();
  assert.equal(e['map-title'].textContent,'AMD OpenCL 單元數量示意');
  assert.equal(e['active-cores'].textContent,'32');
});
