/* Maine First nav: mobile toggle, close on link/Esc, scrollspy active state */
(function(){
  var nav=document.querySelector('.mf-nav'); if(!nav) return;
  var toggle=nav.querySelector('.mf-toggle');
  function setOpen(open){nav.dataset.open=open?'true':'false'; if(toggle)toggle.setAttribute('aria-expanded',open?'true':'false');}
  if(toggle){toggle.addEventListener('click',function(){setOpen(nav.dataset.open!=='true');});}
  nav.addEventListener('click',function(e){if(e.target.closest('a'))setOpen(false);});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'){setOpen(false); if(toggle)toggle.focus();}});
  document.addEventListener('click',function(e){if(nav.dataset.open==='true'&&!nav.contains(e.target))setOpen(false);});
  /* Scrollspy only where sections exist (front page) */
  var links={}; nav.querySelectorAll('[data-spy]').forEach(function(a){links[a.dataset.spy]=a;});
  var sections=Object.keys(links).map(function(id){return document.getElementById(id);}).filter(Boolean);
  if(sections.length&&'IntersectionObserver' in window){
    var io=new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if(en.isIntersecting){
          Object.values(links).forEach(function(a){a.removeAttribute('aria-current');});
          links[en.target.id].setAttribute('aria-current','true');
        }
      });
    },{rootMargin:'-35% 0px -55% 0px'});
    sections.forEach(function(s){io.observe(s);});
  }
})();
