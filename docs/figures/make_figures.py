import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

IND="#4F46E5"; LIGHT="#EEF0FF"; GRN="#E7F8EF"; ORG="#FFF3E0"; GRY="#F1F2F6"; TXT="#1F2333"

def box(ax,x,y,w,h,text,fc=LIGHT,ec=IND,fs=10,bold=False):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.08",fc=fc,ec=ec,lw=1.4))
    ax.text(x,y,text,ha="center",va="center",fontsize=fs,color=TXT,fontweight="bold" if bold else "normal",family="DejaVu Sans")

def arrow(ax,a,b,label=None,style="-",rad=0.0,lx=0,ly=0):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=13,lw=1.2,color="#555B70",linestyle=style,
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        ax.text((a[0]+b[0])/2+lx,(a[1]+b[1])/2+ly,label,fontsize=8,color="#555B70",ha="center",style="italic")

# ---- LangGraph workflow ----
fig,ax=plt.subplots(figsize=(10,8.2)); ax.set_xlim(0,10); ax.set_ylim(0,10); ax.axis("off")
box(ax,5,9.5,1.6,0.5,"START",fc=GRY,ec="#888",bold=True)
box(ax,5,8.5,3.2,0.65,"preprocess\n(PersonalizationAgent)")
box(ax,5,7.3,3.2,0.65,"guardrail\n(GuardrailAgent)",fc=ORG,ec="#C77700")
box(ax,1.4,5.6,2.2,0.65,"smalltalk\n(fast LLM)")
box(ax,5,5.6,2.6,0.65,"retrieve\n(Chroma vector search)",fc=GRN,ec="#1F9D5A")
box(ax,8.6,4.0,2.4,0.65,"generate_general\n(LLM knowledge)")
box(ax,5,4.4,2.6,0.65,"rerank\n(RerankerAgent)",fc=GRN,ec="#1F9D5A")
box(ax,5,3.0,2.8,0.65,"generate_rag\n(AcademicAgent + citations)")
box(ax,5,1.6,3.0,0.65,"finalize\n(save to memory)")
box(ax,5,0.55,1.6,0.5,"END",fc=GRY,ec="#888",bold=True)
arrow(ax,(5,9.25),(5,8.83)); arrow(ax,(5,8.17),(5,7.63))
arrow(ax,(3.6,7.1),(1.6,5.93),"small talk",style="--",lx=-0.5)
arrow(ax,(5,6.97),(5,5.93),"has notes",style="--",lx=0.6)
arrow(ax,(6.4,7.1),(8.6,4.33),"no notes",style="--",lx=0.7)
arrow(ax,(3.4,7.3),(3.5,1.75),style="--",rad=0.45); ax.text(2.55,3.3,"blocked",fontsize=8,color="#555B70",style="italic")
arrow(ax,(5,5.27),(5,4.73))
arrow(ax,(5,4.07),(5,3.33),"relevant",style="--",lx=0.55)
arrow(ax,(6.3,4.4),(7.4,4.1),"not relevant",style="--",ly=0.2)
arrow(ax,(5,2.67),(5,1.93)); arrow(ax,(8.6,3.67),(6.5,1.75)); arrow(ax,(1.4,5.27),(3.5,1.75))
arrow(ax,(5,1.27),(5,0.8))
ax.text(5,10.05,"Study Buddy — LangGraph StateGraph",ha="center",fontsize=13,fontweight="bold",color=IND)
ax.text(9.9,0.1,"dashed = conditional edge   |   SqliteSaver checkpointer keeps per-chat memory",ha="right",fontsize=8,color="#555B70")
plt.savefig("docs/figures/langgraph_workflow.png",dpi=200,bbox_inches="tight"); plt.close()

# ---- System architecture ----
fig,ax=plt.subplots(figsize=(11,5.6)); ax.set_xlim(0,11); ax.set_ylim(0,6); ax.axis("off")
ax.text(5.5,5.75,"Study Buddy — System Architecture",ha="center",fontsize=13,fontweight="bold",color=IND)
box(ax,1.2,3.2,1.9,1.0,"Student\n(browser)",fc=GRY,ec="#888",bold=True)
box(ax,3.5,3.2,2.0,1.3,"React dashboard\nchat · upload\nmodes · sources",fc=LIGHT)
box(ax,6.0,3.2,2.0,1.3,"FastAPI\nREST backend\n/chat /upload",fc=LIGHT)
box(ax,8.9,4.6,2.9,1.0,"LangGraph workflow\n(4 agents as nodes)",fc="#F3F0FF",ec="#7C3AED",bold=True)
box(ax,9.45,3.1,2.4,0.9,"LangChain LCEL chains\nGroq gpt-oss-120b / 20b",fc=LIGHT)
box(ax,7.4,1.3,2.4,1.0,"ChromaDB\nper-student vectors\n(MiniLM embeddings)",fc=GRN,ec="#1F9D5A")
box(ax,10.0,1.3,1.9,1.0,"MongoDB /\nSQLite\nchat history",fc=ORG,ec="#C77700")
box(ax,4.6,1.3,2.4,1.0,"LangChain loaders\n+ text splitter\n(PDF/DOCX/TXT)",fc=GRN,ec="#1F9D5A")
arrow(ax,(2.15,3.2),(2.5,3.2)); arrow(ax,(4.5,3.2),(5.0,3.2),"HTTP/JSON",ly=0.15)
arrow(ax,(7.0,3.5),(7.45,4.4)); arrow(ax,(9.45,4.1),(9.45,3.55))
arrow(ax,(7.9,4.1),(7.5,1.8)); ax.text(7.25,3.0,"retrieve",fontsize=8,color="#555B70",style="italic")
arrow(ax,(6.0,2.55),(5.0,1.8),"upload",lx=-0.3); arrow(ax,(5.8,1.3),(6.2,1.3))
arrow(ax,(7.0,2.6),(9.8,1.8)); ax.text(9.0,2.25,"log",fontsize=8,color="#555B70",style="italic")
plt.savefig("docs/figures/architecture.png",dpi=200,bbox_inches="tight"); plt.close()
print("ok")
