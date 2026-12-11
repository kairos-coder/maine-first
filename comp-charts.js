// Maine First chamber composition — Highcharts via jsDelivr (code.highcharts.com returns 403).
// Certified Nov 2026: Senate 11R/24D, House 61R/87D/3I. Red=good(R), Blue=bad(D).
(function(){
  var data={senate:[{name:'Republican',y:11,color:'#cb1414'},{name:'Democrat',y:24,color:'#2456a6'}],
            house:[{name:'Republican',y:61,color:'#cb1414'},{name:'Democrat',y:87,color:'#2456a6'},{name:'Independent',y:3,color:'#747474'}]};
  function draw(id,title,series,total){
    var el=document.getElementById(id); if(!el||!window.Highcharts) return;
    Highcharts.chart(id,{chart:{type:'bar',backgroundColor:'#fcfbf9',height:200,style:{fontFamily:'Archivo, sans-serif'}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'18px'}},
      xAxis:{categories:['Seats'],labels:{style:{color:'#101010'}}},
      yAxis:{min:0,max:total,title:{text:null},labels:{style:{color:'#63615d'}},gridLineColor:'#ddd6c8'},
      legend:{reversed:true,itemStyle:{color:'#101010'}},credits:{enabled:false},
      tooltip:{pointFormat:'<b>{point.y}</b> seats'},
      plotOptions:{series:{stacking:'normal',borderWidth:0,dataLabels:{enabled:true,color:'#ffffff',style:{textOutline:'none',fontWeight:'900'},format:'{point.y}'}}},
      series:series.slice().reverse().map(function(s){return{name:s.name,data:[s.y],color:s.color}})});
  }
  draw('comp-senate','Senate — 35 seats',data.senate,35);
  draw('comp-house','House — 151 seats',data.house,151);
})();
