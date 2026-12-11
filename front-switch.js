// Mobile front-page switcher: Opinion | The Wire. Desktop shows both columns.
(function(){
  var front=document.querySelector(".front");
  var btns=[].slice.call(document.querySelectorAll("[data-front-view]"));
  if(!front||!btns.length) return;
  function set(view,scroll){
    if(view!=="wire") view="opinion";
    front.dataset.view=view;
    btns.forEach(function(b){b.setAttribute("aria-pressed",String(b.dataset.frontView===view));});
    try{localStorage.setItem("mf-front-view",view);}catch(e){}
    if(scroll) document.querySelector(".front-switch").scrollIntoView({block:"start"});
  }
  btns.forEach(function(b){b.addEventListener("click",function(){set(b.dataset.frontView,false);});});
  document.querySelectorAll("a[href$=\"#wire\"],a[href$=\"#graphics\"]").forEach(function(a){
    a.addEventListener("click",function(){set(a.hash==="#wire"?"wire":"opinion",false);});
  });
  var initial=location.hash==="#wire"?"wire":null;
  if(!initial){try{initial=localStorage.getItem("mf-front-view");}catch(e){}}
  set(initial||"opinion",false);
  window.addEventListener("hashchange",function(){
    if(location.hash==="#wire") set("wire",true);
    if(location.hash==="#graphics") set("opinion",true);
  });
})();
