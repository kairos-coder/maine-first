// Maine First parliament — BFTH item-series style, every seat = one member.
// Hover: photo/name/district preview. Click: politician page. Red=good, Blue=bad.
(function(){
  var COLORS={R:'#EF4444',D:'#3B82F6',I:'#747474',T:'#B8860B'};
  var NAMES={R:'Republican',D:'Democrat',I:'Independent',T:'Tribal'};
  function slug(m){return m.photo?m.photo.split('/').pop().replace(/\.jpg$/,''):m.name.toLowerCase().replace(/[^a-z]+/g,'-').replace(/^-|-$/g,'');}
  function esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');}
  function draw(id,title,members,chamber,height){
    var order={R:0,I:1,T:2,D:3};
    members=members.slice().sort(function(a,b){return (order[a.party]??4)-(order[b.party]??4)||(a.district||999)-(b.district||999);});
    var counts={}; members.forEach(function(m){var k=m.party||'V';counts[k]=(counts[k]||0)+1;});
    var sub=Object.keys(counts).map(function(k){return '<span style="color:'+(COLORS[k]||'#a3a3a3')+';font-weight:900">'+(NAMES[k]||'Vacant')+' '+counts[k]+'</span>';}).join(' · ');
    var data=members.map(function(m){
      var page='politicians/'+chamber+'-'+slug(m)+'.html';
      return {name:m.name,y:1,color:COLORS[m.party]||'#a3a3a3',party:m.party,district:m.district,
        town:m.town||m.county||'',photo:m.photo||'',page:(m.name==='Vacant'?m.profile_url:page)};
    });
    Highcharts.chart(id,{
      chart:{type:'item',backgroundColor:'transparent',height:height,style:{fontFamily:'Archivo, sans-serif'}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'22px'}},
      subtitle:{text:sub+'<br><span style="color:#63615d;font-size:12px">Hover a seat for the member · click for their page</span>',useHTML:true,align:'left'},
      credits:{enabled:false},legend:{enabled:false},
      tooltip:{useHTML:true,backgroundColor:'#030712',borderColor:'#cb1414',style:{color:'#ffffff'},padding:10,
        formatter:function(){var p=this.point;
          var img=p.photo?'<img src="'+p.photo+'" alt="" style="width:84px;height:100px;object-fit:cover;float:left;margin-right:10px;border:2px solid '+p.color+'">':'';
          return '<div style="min-width:210px;overflow:hidden">'+img+'<b style="color:'+p.color+';font-size:16px">'+esc(p.name)+'</b><br>'+
            (NAMES[p.party]||'Vacant')+(p.district?' · District '+p.district:'')+(p.town?'<br>'+esc(p.town):'')+
            '<br><span style="color:#f5eee5;text-decoration:underline">Open politician page →</span></div>';}},
      series:[{name:'Seats',data:data,dataLabels:{enabled:false},
        center:['50%','92%'],size:'175%',startAngle:-100,endAngle:100,
        itemPadding:1,
        point:{borderColor:'#000000',borderWidth:1,events:{
          click:function(){window.location.href=this.page;},
          mouseOver:function(){var c=this;this.series.data.forEach(function(p){if(p.graphic)p.graphic.attr({opacity:p.party===c.party?1:0.25});});},
          mouseOut:function(){this.series.data.forEach(function(p){if(p.graphic)p.graphic.attr({opacity:1});});}
        }}}]
    });
  }
  function init(){
    fetch('data/roster.json').then(function(r){return r.json();}).then(function(d){
      draw('comp-senate','Senate — 35 seats',d.senate,'senate',480);
      draw('comp-house','House — 151 seats + 4 Tribal',d.house,'house',640);
    }).catch(function(){/* fallback text in HTML stands */});
  }
  if(window.Highcharts&&Highcharts.seriesTypes&&Highcharts.seriesTypes.item){init();}
  else{var s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/highcharts@11/modules/item-series.js';s.onload=init;document.head.appendChild(s);}
})();
