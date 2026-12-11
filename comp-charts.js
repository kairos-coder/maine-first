// Maine First parliament — BFTH item-series style, every seat = one member.
// Seat dots ARE the member photos, clipped round, party ring: red = Republican, blue = Democrat.
// Hover: name/district preview. Click: politician page.
(function(){
  var COLORS={R:'#EF4444',D:'#3B82F6',I:'#747474',T:'#D4A017'};
  var NAMES={R:'Republican',D:'Democrat',I:'Independent',T:'Tribal'};
  function slug(m){return m.photo?m.photo.split('/').pop().replace(/\.jpg$/,''):m.name.toLowerCase().replace(/[^a-z]+/g,'-').replace(/^-|-$/g,'');}
  function esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');}

  // Paint each member's photo as their seat: own parliament layout
  // (Highcharts item wedges don't give per-member dot geometry at 35 seats).
  function paintFaces(chart,opts){
    if(chart._faces){chart._faces.destroy();chart._faces=null;}
    var s=chart.series[0]; if(!s||!s.data.length)return;
    // Hide underlying item-series dots fully: series group + each point graphic.
    // (Opacity alone resurrects on hover/mouseOut state changes.)
    if(s.group){s.group.hide();s.group.attr({visibility:"hidden",opacity:0});}
    if(s.markerGroup){s.markerGroup.hide();}
    s.data.forEach(function(p){if(p.graphic){p.graphic.hide();p.graphic.attr({visibility:"hidden",opacity:0});if(p.graphic.element)p.graphic.element.style.display="none";}});
    var rows=opts.rows, n=s.data.length;
    var cx=chart.chartWidth/2, cy=chart.plotTop+chart.plotHeight;
    var outer=Math.min(chart.plotWidth/2-16,chart.plotHeight-8)*opts.scale;
    var inner=outer*0.42;
    var radii=[],weights=[],wsum=0;
    for(var i=0;i<rows;i++){var rr=rows===1?outer:inner+(outer-inner)*i/(rows-1);radii.push(rr);weights.push(rr);wsum+=rr;}
    var perRow=weights.map(function(w){return Math.max(1,Math.round(n*w/wsum));});
    while(perRow.reduce(function(a,b){return a+b;},0)>n)perRow[perRow.indexOf(Math.max.apply(null,perRow))]--;
    while(perRow.reduce(function(a,b){return a+b;},0)<n)perRow[rows-1]++;
    var slots=[];
    radii.forEach(function(rr,row){
      for(var j=0;j<perRow[row];j++){
        var t=perRow[row]===1?0.5:j/(perRow[row]-1);
        var ang=Math.PI*(1-t); // left -> right over the top
        slots.push({x:cx+rr*Math.cos(ang),y:cy-rr*Math.sin(ang),ang:ang,row:row});
      }
    });
    slots.sort(function(a,b){return b.ang-a.ang||a.row-b.row;});
    var rowGap=rows>1?(outer-inner)/(rows-1):outer*0.3;
    var arcGap=Math.PI*inner/Math.max(perRow[0],1);
    var r=Math.min(rowGap,arcGap)*0.52*opts.grow; cy-=r*0.95;
    var g=chart.renderer.g('seat-faces').attr({zIndex:6}).add();
    chart._faces=g;
    var tip=chart._tip;
    if(!tip){tip=document.createElement('div');chart._tip=tip;
      tip.style.cssText='position:absolute;pointer-events:none;background:#030712;color:#fff;border:2px solid #cb1414;padding:8px 10px;font:14px Archivo,sans-serif;display:none;z-index:9;max-width:240px';
      chart.container.style.position='relative';chart.container.appendChild(tip);}
    s.data.forEach(function(p,i){
      var sl=slots[i]; if(!sl)return; sl={x:sl.x,y:sl.y-r*0.95};
      var face=chart.renderer.g('seat-face').add(g);
      face.element.style.cursor='pointer';
      if(p.photo){
        var img=chart.renderer.image(p.photo,sl.x-r,sl.y-r,r*2,r*2).add(face);
        img.element.setAttribute('preserveAspectRatio','xMidYMin slice');
        img.element.style.clipPath='circle(50% at 50% 50%)';
        img.element.style.webkitClipPath='circle(50% at 50% 50%)';
      }else{
        chart.renderer.circle(sl.x,sl.y,r).attr({fill:p.color}).add(face);
      }
      chart.renderer.circle(sl.x,sl.y,Math.max(r-opts.ring/2,1))
        .attr({fill:'none',stroke:p.color,'stroke-width':opts.ring}).add(face);
      p._face=face;
      face.on('click',function(){window.location.href=p.page;});
      face.on('mouseover',function(){
        s.data.forEach(function(q){if(q._face)q._face.attr({opacity:q.party===p.party?1:0.2});});
        tip.innerHTML='<b style="color:'+p.color+'">'+esc(p.name)+'</b><br>'+(NAMES[p.party]||'Vacant')+
          (p.district?' \u00b7 District '+p.district:'')+(p.town?'<br>'+esc(p.town):'');
        tip.style.display='block';
        tip.style.left=Math.min(sl.x+14,chart.chartWidth-250)+'px';
        tip.style.top=Math.max(sl.y-10,0)+'px';
      });
      face.on('mouseout',function(){
        s.data.forEach(function(q){if(q._face)q._face.attr({opacity:1});});
        tip.style.display='none';
      });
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
      chart:{type:'item',backgroundColor:'transparent',height:(mobile?opts.heightMobile:opts.height),animation:false,
        style:{fontFamily:'Archivo, sans-serif'},
        events:{render:function(){paintFaces(this,opts);}}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'22px'}},
      subtitle:{text:sub+'<br><span style="color:#63615d;font-size:12px">Every seat is the member · tap a face for their page</span>',useHTML:true,align:'left'},
      credits:{enabled:false},legend:{enabled:false},
      tooltip:{useHTML:true,backgroundColor:'#030712',borderColor:'#cb1414',style:{color:'#ffffff'},padding:10,
        formatter:function(){var p=this.point;
          var img=p.photo?'<img src="'+p.photo+'" alt="" style="width:84px;height:100px;object-fit:cover;float:left;margin-right:10px;border:2px solid '+p.color+'">':'';
          return '<div style="min-width:min(210px,72vw);overflow:hidden">'+img+'<b style="color:'+p.color+';font-size:16px">'+esc(p.name)+'</b><br>'+
            (NAMES[p.party]||'Vacant')+(p.district?' · District '+p.district:'')+(p.town?'<br>'+esc(p.town):'')+
            '<br><span style="color:#f5eee5;text-decoration:underline">Open politician page →</span></div>';}},
      series:[{name:'Seats',enableMouseTracking:false,states:{hover:{enabled:false},inactive:{enabled:false}},data:data,dataLabels:{enabled:false},animation:false,
        center:[(mobile?'46%':'50%'),(mobile?'86%':'92%')],
        size:(mobile?opts.sizeMobile:opts.size),startAngle:-100,endAngle:100,
        itemPadding:opts.padding,rows:opts.rows,
        point:{borderColor:'#000000',borderWidth:1,events:{
          click:function(){window.location.href=this.page;},
          mouseOver:function(){var c=this;this.series.data.forEach(function(p){var o=p.party===c.party?1:0.2;
            if(p._face)p._face.attr({opacity:o});});},
          mouseOut:function(){this.series.data.forEach(function(p){
            if(p._face)p._face.attr({opacity:1});});}
        }}}]
    });
  }
  function init(){
    fetch('data/roster.json').then(function(r){return r.json();}).then(function(d){
      // Senate: bigger faces. House: zoomed out a bit so 155 faces breathe.
      draw('comp-senate','Senate — 35 seats',d.senate,'senate',
        {height:540,heightMobile:400,size:'178%',sizeMobile:'112%',ring:4,grow:1.25,padding:2,rows:4,scale:0.97});
      draw('comp-house','House — 151 seats + 4 Tribal',d.house,'house',
        {height:660,heightMobile:500,size:'152%',sizeMobile:'92%',ring:2.5,grow:1.15,padding:1,rows:8,scale:0.88});
    }).catch(function(){/* fallback text in HTML stands */});
  }
  if(window.Highcharts&&Highcharts.seriesTypes&&Highcharts.seriesTypes.item){init();}
  else{var s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/highcharts@11/modules/item-series.js';s.onload=init;document.head.appendChild(s);}
})();
