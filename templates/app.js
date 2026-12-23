(function(){
"use strict";
var root=document.documentElement;
// Theme toggle (dark by default; saved choice wins)
var toggle=document.getElementById('theme-toggle');
if(toggle){toggle.addEventListener('click',function(){
  var next=root.dataset.theme==='light'?'dark':'light';
  root.dataset.theme=next;
  try{localStorage.setItem('avidflick-theme',next);localStorage.setItem('avidflick-theme-set','1');}catch(e){}
});}
// Announcement dismiss
var ann=document.getElementById('announcement');
try{if(localStorage.getItem('avidflick-announcement')==='closed'&&ann)ann.style.display='none';}catch(e){}
var annClose=document.getElementById('announcement-close');
if(annClose){annClose.addEventListener('click',function(){ann.style.display='none';
  try{localStorage.setItem('avidflick-announcement','closed');}catch(e){}});}
// Mobile menu + Topics dropdown
var burger=document.getElementById('hamburger'),nav=document.getElementById('main-nav');
if(burger){burger.addEventListener('click',function(){
  var open=nav.classList.toggle('open');burger.setAttribute('aria-expanded',open);});}
document.querySelectorAll('.dropdown-btn').forEach(function(btn){
  btn.addEventListener('click',function(){
    var li=btn.parentElement,open=li.classList.toggle('open');
    btn.setAttribute('aria-expanded',open);});});
// Search (title + excerpt + category + tags)
var overlay=document.getElementById('search-overlay'),input=document.getElementById('search-input'),
    results=document.getElementById('search-results'),index=null;
function openSearch(){overlay.hidden=false;input.focus();
  if(!index){fetch('/search-index.json').then(function(r){return r.json();})
    .then(function(d){index=d;runSearch();}).catch(function(){results.innerHTML='<li>Search index unavailable.</li>';});}}
function closeSearch(){overlay.hidden=true;}
function runSearch(){
  if(!index)return;var q=input.value.trim().toLowerCase();
  var hits=q?index.filter(function(p){return (p.title+' '+p.excerpt+' '+
    p.categories.join(' ')+' '+p.tags.join(' ')).toLowerCase().indexOf(q)>-1;}):index.slice(0,8);
  results.innerHTML=hits.length?hits.map(function(p){
    return '<li><a href="'+p.url+'">'+p.title+'</a><span>'+p.categories.join(', ')+' · '+p.date+'</span></li>';
  }).join(''):'<li>No posts found.</li>';}
var so=document.getElementById('search-open'),sc=document.getElementById('search-close');
if(so)so.addEventListener('click',openSearch);
if(sc)sc.addEventListener('click',closeSearch);
if(input)input.addEventListener('input',runSearch);
document.addEventListener('keydown',function(e){if(e.key==='Escape')closeSearch();});
if(overlay)overlay.addEventListener('click',function(e){if(e.target===overlay)closeSearch();});
// Copy code + copy link
function copyText(text,btn,label){
  function done(){var old=btn.textContent;btn.textContent='Copied!';
    setTimeout(function(){btn.textContent=old;},2000);}
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(text).then(done).catch(function(){fallback();});
  }else fallback();
  function fallback(){var ta=document.createElement('textarea');ta.value=text;
    document.body.appendChild(ta);ta.select();try{document.execCommand('copy');done();}catch(e){}
    document.body.removeChild(ta);}}
document.querySelectorAll('.copy-btn').forEach(function(btn){
  btn.addEventListener('click',function(){
    var code=btn.closest('.code-block').querySelector('code');
    copyText(code.innerText,btn);});});
document.querySelectorAll('.copy-link').forEach(function(btn){
  btn.addEventListener('click',function(){copyText(btn.dataset.url,btn);});});
// Blog category filter + sort (current page)
var pills=document.querySelectorAll('.pill');
pills.forEach(function(pill){pill.addEventListener('click',function(){
  pills.forEach(function(p){p.classList.remove('is-active');});
  pill.classList.add('is-active');
  var f=pill.dataset.filter;
  document.querySelectorAll('.card').forEach(function(card){
    card.style.display=(f==='All'||card.dataset.category===f)?'':'none';});});});
var sort=document.getElementById('sort-toggle');
if(sort){sort.addEventListener('change',function(){
  var grid=document.querySelector('.card-grid');if(!grid)return;
  var cards=Array.prototype.slice.call(grid.querySelectorAll('.card'));
  cards.sort(function(a,b){return sort.value==='oldest'
    ?a.dataset.date.localeCompare(b.dataset.date)
    :b.dataset.date.localeCompare(a.dataset.date);});
  cards.forEach(function(c){grid.appendChild(c);});});}
// TOC scroll-highlighting (left rail)
var tocLinks={};
document.querySelectorAll('.toc a[href^="#"]').forEach(function(a){
  tocLinks[a.getAttribute('href').slice(1)]=a.parentElement;});
var headings=document.querySelectorAll('.post-body h2[id], .post-body h3[id]');
if(headings.length&&'IntersectionObserver' in window){
  var obs=new IntersectionObserver(function(entries){
    entries.forEach(function(en){if(en.isIntersecting){
      Object.keys(tocLinks).forEach(function(k){tocLinks[k].classList.remove('active');});
      var li=tocLinks[en.target.id];if(li)li.classList.add('active');}});},
    {rootMargin:'-80px 0px -70% 0px'});
  headings.forEach(function(h){obs.observe(h);});}
// Reading progress + back to top
var progress=document.querySelector('.progress'),topBtn=document.getElementById('back-to-top');
window.addEventListener('scroll',function(){
  var y=window.scrollY,h=document.documentElement.scrollHeight-window.innerHeight;
  if(progress)progress.style.width=(h>0?(y/h*100):0)+'%';
  if(topBtn)topBtn.hidden=y<400;},{passive:true});
if(topBtn)topBtn.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
})();

// Click-to-play YouTube facade: iframe (and YouTube cookies) load only after a click.
document.querySelectorAll('.video-facade').forEach(function(btn){
  btn.addEventListener('click',function(){
    var id=btn.getAttribute('data-youtube-id');
    var frame=document.createElement('iframe');
    frame.src='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0';
    frame.title='YouTube video player';
    frame.allow='accelerometer; autoplay; encrypted-media; picture-in-picture; web-share';
    frame.allowFullscreen=true;
    btn.replaceChildren(frame);
    btn.classList.add('video-playing');
  },{once:true});
});

// Scroll the category index so the current post is visible in the list.
document.querySelectorAll('.cat-index-list').forEach(function(list){
  var current=list.querySelector('li.is-current');
  if(current)list.scrollTop=current.offsetTop-list.clientHeight/2;
});
