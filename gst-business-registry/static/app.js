document.addEventListener("DOMContentLoaded",()=>{
 const tabs=document.querySelectorAll(".tab");
 tabs.forEach(t=>t.addEventListener("click",()=>{
  tabs.forEach(x=>x.classList.remove("active")); t.classList.add("active");
  const mode=t.dataset.mode, input=document.getElementById("searchInput"), hidden=document.getElementById("searchMode");
  if(hidden) hidden.value=mode;
  if(input) input.placeholder=mode==="gstin"?"ENTER 15-DIGIT GSTIN (E.G. 27AABCU9603R1ZM)":"ENTER BUSINESS NAME (E.G. URBAN COMPANY)";
 }));
 const menu=document.getElementById("menuBtn");
 if(menu) menu.addEventListener("click",()=>document.querySelector(".topbar nav").classList.toggle("open"));
});
function copyText(id){const el=document.getElementById(id); if(!el)return; navigator.clipboard.writeText(el.textContent).then(()=>alert("API key copied."));}
