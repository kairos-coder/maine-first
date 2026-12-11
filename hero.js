/* Maine First hero rotation — NightCafe backgrounds, crossfade 7s */
(function(){
  var picks=[
    ["assets/bg/coast-flag.jpg","Rugged Maine coast"],
    ["assets/bg/editorial-desk.jpg","Maine editorial desk"],
    ["assets/bg/pine-cathedral.jpg","Ancient pine cathedral"],
    ["assets/bg/eagle-sun.jpg","Bald eagle"],
    ["assets/bg/war-room.jpg","War room"],
    ["assets/bg/pepe-maine.jpg","Pepe Maine"]
  ];
  var head=document.querySelector(".masthead"); if(!head) return;
  var layers=[0,1].map(function(){var d=document.createElement("div");d.className="hero-bg";d.setAttribute("aria-hidden","true");head.prepend(d);return d;});
  var credit=document.createElement("span");credit.className="hero-credit";head.appendChild(credit);
  var i=Math.floor(Math.random()*picks.length), cur=0;
  function show(n){
    var next=layers[1-cur];
    next.style.backgroundImage="url("+picks[n][0]+")";
    next.classList.add("on"); layers[cur].classList.remove("on");
    credit.textContent="NightCafe · "+picks[n][1]; cur=1-cur;
  }
  layers[0].style.backgroundImage="url("+picks[i][0]+")"; layers[0].classList.add("on");
  credit.textContent="NightCafe · "+picks[i][1];
  picks.forEach(function(p){var im=new Image();im.src=p[0];});
  if(!window.matchMedia("(prefers-reduced-motion: reduce)").matches){
    setInterval(function(){i=(i+1)%picks.length;show(i);},7000);
  }
})();
