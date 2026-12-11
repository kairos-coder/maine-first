// Maine First chamber composition — Highcharts CDN, HTML fallback bars stay if CDN fails.
// Certified Nov 2026 results: Senate 24D-11R, House 87D-61R-3I. Red=good/ours(R), Blue=bad/theirs(D).
(function(){
  var data={senate:[{name:'Republican',y:11,color:'#cb1414'},{name:'Democrat',y:24,color:'#2456a6'}],
            house:[{name:'Republican',y:61,color:'#cb1414'},{name:'Democrat',y:87,color:'#2456a6'},{name:'Independent',y:3,color:'#747474'}]};
  function draw(id,title,series){
    if(!window.Highcharts) return; // fallback bars already in HTML
    Highcharts.chart(id,{chart:{type:'bar',backgroundColor:'transparent',height:180},
      title:{text:title,style:{color:'#f5eee5',fontFamily:'Archivo',fontWeight:'900'}},
      xAxis:{categories:['Seats'],labels:{style:{color:'#f5eee5'}}},
      yAxis:{min:0,title:{text:null},labels:{style:{color:'#a3a3a3'}},gridLineColor:'#333'},
      legend:{itemStyle:{color:'#f5eee5'}},credits:{enabled:false},
      plotOptions:{series:{stacking:'normal',dataLabels:{enabled:true,color:'#fff',format:'{point.y}'}}},
      series:series.map(function(s){return{name:s.name,data:[s.y],color:s.color}})});
  }
  draw('comp-senate','Senate — 35 seats',data.senate);
  draw('comp-house','House — 151 seats',data.house);
})();
