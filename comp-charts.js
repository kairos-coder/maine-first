// Maine First chamber composition — BFTH-style Highcharts item-series parliament chart.
// Senate 11R/23D/1 vacant (District 29); House 61R/87D/3I. Red=good, Blue=bad.
(function(){
  function draw(id,title,data){
    var el=document.getElementById(id); if(!el||!window.Highcharts) return;
    Highcharts.chart(id,{
      chart:{type:'item',backgroundColor:'transparent',height:360,style:{fontFamily:'Archivo, sans-serif'}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'20px'}},
      credits:{enabled:false},legend:{enabled:false},
      tooltip:{useHTML:true,backgroundColor:'#030712',style:{color:'#ffffff'},
        formatter:function(){return '<div style="color:#fff"><span style="color:'+this.point.color+';font-weight:bold">'+this.point.name+'</span><br><span style="display:inline-block;width:12px;height:12px;background:'+this.point.color+';border-radius:50%;margin-right:6px"></span>Seats: '+this.point.y+'</div>';}},
      series:[{name:'Seats',keys:['name','y','color','label'],data:data,
        dataLabels:{enabled:true,useHTML:true,
          formatter:function(){return '<span style="color:'+this.point.color+';font-weight:900;white-space:normal">'+this.point.label+'<br>'+this.point.y+'</span>';},
          style:{textOutline:'none',fontWeight:'900',fontSize:'15px'}},
        center:['50%','88%'],size:'160%',startAngle:-100,endAngle:100,
        point:{borderColor:'#000000',borderWidth:1,events:{
          mouseOver:function(){var c=this;this.series.data.forEach(function(p){if(p!==c&&p.graphic)p.graphic.attr({opacity:0.3});});},
          mouseOut:function(){this.series.data.forEach(function(p){if(p.graphic)p.graphic.attr({opacity:1});});}
        }}}]
    });
  }
  function init(){
    draw('comp-senate','Senate — 35 seats',[
      ['Republican Party',11,'#EF4444','Republican'],
      ['Democratic Party',23,'#3B82F6','Democrat'],
      ['Vacant',1,'#a3a3a3','Vacant']]);
    draw('comp-house','House — 151 seats',[
      ['Republican Party',61,'#EF4444','Republican'],
      ['Democratic Party',87,'#3B82F6','Democrat'],
      ['Independent',3,'#747474','Independent']]);
  }
  if(window.Highcharts && Highcharts.seriesTypes && Highcharts.seriesTypes.item){init();}
  else{
    var s=document.createElement('script');
    s.src='https://cdn.jsdelivr.net/npm/highcharts@11/modules/item-series.js';
    s.onload=init; document.head.appendChild(s);
  }
})();
