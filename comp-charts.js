// Maine First parliament — BFTH item-series style, every seat = one member.
// Seat dots ARE the member photos, clipped round, party ring: red=good, blue=bad.
// Hover: name/district preview. Click: politician page.
(function(){
  var COLORS={R:'#EF4444',D:'#3B82F6',I:'#747474',T:'#D4A017'};
  var NAMES={R:'Republican',D:'Democrat',I:'Independent',T:'Tribal'};
  function slug(m){return m.photo?m.photo.split('/').pop().replace(/\.jpg$/,''):m.name.toLowerCase().replace(/[^a-z]+/g,'-').replace(/^-|-$/g,'');}
  function esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');}

  // Paint each member's photo into their seat circle, ringed in party color.
  function paintFaces(chart,ringW,grow){
    if(chart._faces){chart._faces.destroy();chart._faces=null;}
    var s=chart.series[0]; if(!s||!s.data.length||!s.data[0].graphic)return;
    var g=chart.renderer.g('seat-faces').attr({zIndex:6}).add();
    g.element.style.pointerEvents='none';
    chart._faces=g;
    s.data.forEach(function(p){
      if(!p.graphic)return;
      var b=p.graphic.getBBox();
      var r=Math.min(b.width,b.height)/2*grow, cx=b.x+b.width/2, cy=b.y+b.height/2;
      var face=chart.renderer.g('seat-face').add(g);
      if(p.photo){
        var img=chart.renderer.image(p.photo,cx-r,cy-r,r*2,r*2).add(face);
        img.element.setAttribute('preserveAspectRatio','xMidYMin slice');
        img.element.style.clipPath='circle(50% at 50% 50%)';
        img.element.style.webkitClipPath='circle(50% at 50% 50%)';
      }
      chart.renderer.circle(cx,cy,Math.max(r-ringW/2,1))
        .attr({fill:'none',stroke:p.color,'stroke-width':ringW}).add(face);
      p._face=face;
    });
  }

  function draw(id,title,members,chamber,opts){
    var order={R:0,I:1,T:2,D:3};
    members=members.slice().sort(function(a,b){return (order[a.party]??4)-(order[b.party]??4)||(a.district||999)-(b.district||999);});
    var counts={}; members.forEach(function(m){var k=m.party||'V';counts[k]=(counts[k]||0)+1;});
    var sub=Object.keys(counts).map(function(k){return '<span style="color:'+(COLORS[k]||'#a3a3a3')+';font-weight:900">'+(NAMES[k]||'Vacant')+' '+counts[k]+'</span>';}).join(' · ');
    var data=members.map(function(m){
      var page='politicians/'+chamber+'-'+slug(m)+'.html';
      return {name:m.name,y:1,color:COLORS[m.party]||'#a3a3a3',party:m.party,district:m.district,
        town:m.town||m.county||'',photo:m.photo||'',page:(m.name==='Vacant'?m.profile_url:page)};
    });
    var mobile=window.innerWidth<=640;
    Highcharts.chart(id,{
      chart:{type:'item',backgroundColor:'transparent',height:opts.height,animation:false,
        style:{fontFamily:'Archivo, sans-serif'},
        events:{render:function(){paintFaces(this,opts.ring,opts.grow);}}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'22px'}},
      subtitle:{text:sub+'<br><span style="color:#63615d;font-size:12px">Every seat is the member · tap a face for their page</span>',useHTML:true,align:'left'},
      credits:{enabled:false},legend:{enabled:false},
      tooltip:{useHTML:true,backgroundColor:'#030712',borderColor:'#cb1414',style:{color:'#ffffff'},padding:10,
        formatter:function(){var p=this.point;
          var img=p.photo?'<img src="'+p.photo+'" alt="" style="width:84px;height:100px;object-fit:cover;float:left;margin-right:10px;border:2px solid '+p.color+'">':'';
          return '<div style="min-width:min(210px,72vw);overflow:hidden">'+img+'<b style="color:'+p.color+';font-size:16px">'+esc(p.name)+'</b><br>'+
            (NAMES[p.party]||'Vacant')+(p.district?' · District '+p.district:'')+(p.town?'<br>'+esc(p.town):'')+
            '<br><span style="color:#f5eee5;text-decoration:underline">Open politician page →</span></div>';}},
      series:[{name:'Seats',data:data,dataLabels:{enabled:false},animation:false,
        center:[(mobile?'46%':'50%'),(mobile?'86%':'92%')],
        size:(mobile?opts.sizeMobile:opts.size),startAngle:-100,endAngle:100,
        itemPadding:opts.padding,
        point:{borderColor:'#000000',borderWidth:1,events:{
          click:function(){window.location.href=this.page;},
          mouseOver:function(){var c=this;this.series.data.forEach(function(p){var o=p.party===c.party?1:0.2;
            if(p.graphic)p.graphic.attr({opacity:o}); if(p._face)p._face.attr({opacity:o});});},
          mouseOut:function(){this.series.data.forEach(function(p){
            if(p.graphic)p.graphic.attr({opacity:1}); if(p._face)p._face.attr({opacity:1});});}
        }}}]
    });
  }
  function init(){
    fetch('data/roster.json').then(function(r){return r.json();}).then(function(d){
      // Senate: bigger faces. House: zoomed out a bit so 155 faces breathe.
      draw('comp-senate','Senate — 35 seats',d.senate,'senate',
        {height:560,size:'185%',sizeMobile:'118%',ring:4,grow:1.12,padding:2});
      draw('comp-house','House — 151 seats + 4 Tribal',d.house,'house',
        {height:660,size:'152%',sizeMobile:'92%',ring:2.5,grow:1.08,padding:1});
    }).catch(function(){/* fallback text in HTML stands */});
  }
  if(window.Highcharts&&Highcharts.seriesTypes&&Highcharts.seriesTypes.item){init();}
  else{var s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/highcharts@11/modules/item-series.js';s.onload=init;document.head.appendChild(s);}
})();
