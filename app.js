const DATA_URL="./data/players.json";
const money=new Intl.NumberFormat("en-US",{style:"currency",currency:"EUR",maximumFractionDigits:0});
const body=document.querySelector("#rankings-body");
const searchInput=document.querySelector("#search");
const picker=document.querySelector("#category-picker");
const categoryNames={dembele:"Dembélé",silva:"Silva",ronaldo:"Ronaldo",mendy:"Mendy"};
let categories={dembele:[],silva:[],ronaldo:[],mendy:[]};
let selected="dembele";

function formatValue(value){return typeof value==="number"&&Number.isFinite(value)?money.format(value):"—"}
function render(){
  const players=categories[selected]||[];
  const query=searchInput.value.trim().toLocaleLowerCase();
  const filtered=players.filter(p=>[p.name,p.club,...(p.nationalities||[])].join(" ").toLocaleLowerCase().includes(query));
  body.replaceChildren();
  if(!filtered.length){
    const row=document.createElement("tr"),cell=document.createElement("td");
    cell.colSpan=6;cell.className="message";
    cell.textContent=players.length?"No players match your search.":"No player records have been retrieved for this ranking yet.";
    row.append(cell);body.append(row);
  }else{
    filtered.forEach((p,index)=>{
      const row=document.createElement("tr");
      const rank=document.createElement("td");rank.className="rank";rank.textContent=String(index+1);
      const name=document.createElement("td");name.className="player-cell";
      const link=document.createElement("a");link.textContent=p.name||"Unknown player";link.href=p.profileUrl||"#";
      if(p.profileUrl){link.target="_blank";link.rel="noreferrer"}name.append(link);
      if(p.nationalities?.length){const nat=document.createElement("span");nat.className="nationality";nat.textContent=p.nationalities.join(" · ");name.append(nat)}
      const club=document.createElement("td");club.className="club";club.textContent=p.club||"—";
      const pos=document.createElement("td");pos.className="position";pos.textContent=p.position||"—";
      const age=document.createElement("td");age.className="age";age.textContent=p.age==null?"—":String(p.age);
      const value=document.createElement("td");value.className="value";value.textContent=formatValue(p.marketValue);
      row.append(rank,name,club,pos,age,value);body.append(row);
    });
  }
  document.querySelector("#selected-category").textContent=categoryNames[selected];
  document.querySelector("#category-summary").textContent=`${players.length} players, ranked by market value in euros.`;
  document.querySelector("#result-count").textContent=`Showing ${filtered.length} of ${players.length}.`;
}
function chooseCategory(key){
  if(!Object.hasOwn(categories,key))return;
  selected=key;searchInput.value="";
  document.querySelectorAll("[data-category]").forEach(button=>{
    if(button.dataset.category===key)button.setAttribute("aria-current","true");
    else button.removeAttribute("aria-current");
  });
  picker.open=false;render();
}
document.querySelectorAll("[data-category]").forEach(button=>button.addEventListener("click",()=>chooseCategory(button.dataset.category)));
searchInput.addEventListener("input",render);
async function load(){
  try{
    const response=await fetch(DATA_URL,{cache:"no-store"});
    if(!response.ok)throw new Error(`Data request failed: ${response.status}`);
    const data=await response.json();
    if(data.categories){
      for(const key of Object.keys(categories))categories[key]=Array.isArray(data.categories[key])?data.categories[key]:[];
    }else if(Array.isArray(data.players)){
      for(const key of Object.keys(categories))categories[key]=data.players.filter(p=>p.category===key);
    }
    for(const key of Object.keys(categories)){
      categories[key].sort((a,b)=>(b.marketValue??-1)-(a.marketValue??-1));
      document.querySelector(`#count-${key}`).textContent=`${categories[key].length} players`;
    }
    document.querySelector("#last-updated").textContent=data.updatedAt?`Updated ${new Date(data.updatedAt).toLocaleDateString("en-US",{year:"numeric",month:"short",day:"numeric"})}`:"Update date unavailable";
    render();
  }catch(error){
    console.error(error);
    body.innerHTML='<tr><td colspan="6" class="message">Could not load rankings. Please try again later.</td></tr>';
    document.querySelector("#category-summary").textContent="Rankings currently unavailable.";
    document.querySelector("#result-count").textContent="Unavailable";
  }
}
load();
