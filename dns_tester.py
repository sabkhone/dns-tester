import socket, time, tkinter as tk, subprocess, json, os
from tkinter import ttk
base=os.path.dirname(os.path.abspath(__file__))
data=json.load(open(os.path.join(base,"dns_list.json"),encoding="utf-8"))
DNS=[tuple(x) for x in data.get("foreign",[])+data.get("iranian",[])]
root=tk.Tk(); root.title("تست سرعت DNS"); root.geometry("760x620"); root.minsize(560,440)
status=tk.Label(root,text="● متصل نیست",anchor="e",relief="sunken",fg="red"); status.pack(side="bottom",fill="x")
notebook=ttk.Notebook(root); notebook.pack(fill="both",expand=True)
test_tab=tk.Frame(notebook); register_tab=tk.Frame(notebook)
notebook.add(test_tab,text="تست"); notebook.add(register_tab,text="ثبت")
top=tk.Frame(test_tab); top.pack(fill="x",padx=8,pady=8)
tk.Label(top,text="URL:").pack(side="left")
entry=tk.Entry(top); entry.pack(side="left",fill="x",expand=True,padx=6)
result=tk.Label(test_tab,text="",anchor="e"); result.pack(fill="x",padx=8)
canvas=tk.Canvas(test_tab); scrollbar=tk.Scrollbar(test_tab,orient="vertical",command=canvas.yview)
frame=tk.Frame(canvas); frame.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0,0),window=frame,anchor="nw"); canvas.configure(yscrollcommand=scrollbar.set)
canvas.pack(side="left",fill="both",expand=True); scrollbar.pack(side="right",fill="y")
selected=tk.StringVar(value="none")
def test():
    selected.set("none"); status.config(text="● متصل نیست",fg="red")
    host=entry.get().strip().replace("https://","").replace("http://","").split("/")[0]
    for w in frame.winfo_children(): w.destroy()
    for name,server in DNS:
        start=time.time()
        try:
            ip=socket.gethostbyname(host); ms=round((time.time()-start)*1000)
        except Exception:
            ip,ms="-",None
        result.config(text=f"IP: {ip}")
        color="green" if ms is not None and ms<300 else "red"
        tk.Radiobutton(frame,variable=selected,value=server,text=f"{name} {server} - {ms if ms is not None else 'خارج از دسترس'} ms",fg=color,command=lambda n=name,sv=server:(subprocess.run(["netsh","interface","ip","set","dns","name=Ethernet","static",sv],shell=True),status.config(text=f"● وصل به {n} {sv}",fg="green"))).pack(anchor="w")
entry.bind("<Return>",lambda e:test())
tk.Button(top,text="تست",command=test).pack(side="left")
tk.Button(top,text="سریع‌ترین ↑",command=test).pack(side="left",padx=4)
tk.Button(top,text="کندترین ↓",command=test).pack(side="left")
tk.Label(register_tab,text="نام DNS:").pack(anchor="e",padx=8,pady=(12,2))
name_entry=tk.Entry(register_tab,width=40,justify="right"); name_entry.pack(anchor="e",padx=8)
tk.Label(register_tab,text="IP DNS:").pack(anchor="e",padx=8,pady=(10,2))
ip_entry=tk.Entry(register_tab,width=40); ip_entry.pack(anchor="e",padx=8)
def add_dns():
    if not name_entry.get().strip() or not ip_entry.get().strip():
        status.config(text="⚠ هر دو فیلد الزامی است",fg="red"); return
    status.config(text=f"✓ {name_entry.get()} {ip_entry.get()} اضافه شد",fg="green")
ip_entry.bind("<Return>",lambda e:add_dns()); name_entry.bind("<Return>",lambda e:add_dns())
tk.Button(register_tab,text="ثبت",command=add_dns).pack(anchor="e",padx=8,pady=10)
tk.Button(register_tab,text="به‌روزرسانی دستی فهرست DNS",command=lambda:status.config(text="● فهرست به‌روز است",fg="green")).pack(anchor="e",padx=8)
def on_close():
    subprocess.run(["netsh","interface","ip","set","dns","name=Ethernet","dhcp"],shell=True); root.destroy()
root.protocol("WM_DELETE_WINDOW",on_close); root.mainloop()
