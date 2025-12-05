document.addEventListener('DOMContentLoaded',()=>{
  const checkAll=document.getElementById('checkAll');
  if(checkAll){
    checkAll.addEventListener('change',()=>{
      document.querySelectorAll('input[name="selected"]').forEach(x=>x.checked=checkAll.checked)
    })
  }
})

