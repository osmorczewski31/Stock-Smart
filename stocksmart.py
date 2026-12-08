import sqlite3, csv, tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY,name TEXT NOT NULL,qty INTEGER CHECK(qty>=0),cost INTEGER CHECK(cost>=0),minimum INTEGER CHECK(minimum>=0),target INTEGER CHECK(target>=minimum),active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY,sku TEXT REFERENCES products(sku),kind TEXT,qty INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY);''')
    def seed(self):
        if self.db.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone(): return
        with self.db:
            self.db.executemany('INSERT INTO products(sku,name,qty,cost,minimum,target) VALUES(?,?,?,?,?,?)', [('P101','Notebook',24,250,10,40),('P102','Pens',5,125,10,50),('P103','Desk lamp',12,1800,4,20),('P104','Water bottle',8,750,8,30),('P105','Backpack',15,2200,5,25)])
            self.db.execute("INSERT INTO settings VALUES('seeded')")
    def save(self,sku,name,qty,cost,minimum,target,edit=False):
        if not sku.strip() or not name.strip(): raise ValueError('SKU and name are required.')
        if any(type(x)!=int or x<0 for x in (qty,cost,minimum,target)) or target<minimum: raise ValueError('Use nonnegative integers; target must be at least minimum.')
        with self.db:
            if edit:
                self.db.execute('UPDATE products SET name=?,cost=?,minimum=?,target=? WHERE sku=? AND active=1',(name,cost,minimum,target,sku))
            else: self.db.execute('INSERT INTO products(sku,name,qty,cost,minimum,target) VALUES(?,?,?,?,?,?)',(sku,name,qty,cost,minimum,target))
    def move(self,sku,kind,qty):
        if type(qty)!=int or qty<=0 or kind not in ('Sale','Shipment'): raise ValueError('Enter a positive whole quantity and valid transaction type.')
        with self.db:
            row=self.db.execute('SELECT qty FROM products WHERE sku=? AND active=1',(sku,)).fetchone()
            if row is None: raise ValueError('Product not found.')
            new=row[0]+(qty if kind=='Shipment' else -qty)
            if new<0: raise ValueError('Insufficient stock.')
            self.db.execute('UPDATE products SET qty=? WHERE sku=?',(new,sku))
            self.db.execute('INSERT INTO transactions(sku,kind,qty) VALUES(?,?,?)',(sku,kind,qty))
    def archive(self,sku):
        with self.db:
            row=self.db.execute('SELECT qty FROM products WHERE sku=? AND active=1',(sku,)).fetchone()
            if not row or row[0]!=0: raise ValueError('Only active products with zero stock can be archived.')
            self.db.execute('UPDATE products SET active=0 WHERE sku=?',(sku,))
    def products(self): return self.db.execute('SELECT sku,name,qty,cost,minimum,target FROM products WHERE active=1 ORDER BY sku').fetchall()
    def reorders(self): return [(s,n,q,m,t,t-q) for s,n,q,c,m,t in self.products() if q<=m and t>q]
    def history(self): return self.db.execute('SELECT id,sku,kind,qty,created FROM transactions ORDER BY id DESC').fetchall()
    def export(self,path):
        with open(path,'w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(['SKU','Name','Quantity','Unit cost USD','Reorder point','Target','Recommended order'])
            for s,n,q,c,m,t in self.products(): w.writerow([s,n,q,f'{c/100:.2f}',m,t,t-q if q<=m else 0])

class App:
    def __init__(self,root,store):
        self.root=root; self.store=store; root.title('StockSmart | Inventory Management'); root.geometry('960x600')
        ttk.Label(root,text='StockSmart',font=('Arial',24,'bold')).pack(pady=12)
        self.summary=ttk.Label(root,font=('Arial',13)); self.summary.pack(pady=8)
        self.tabs=ttk.Notebook(root); self.tabs.pack(fill='both',expand=True,padx=16,pady=10)
        self.inv=ttk.Frame(self.tabs); self.reorder=ttk.Frame(self.tabs); self.hist=ttk.Frame(self.tabs)
        for frame,name in [(self.inv,'Inventory'),(self.reorder,'Reorder Center'),(self.hist,'Transaction History')]: self.tabs.add(frame,text=name)
        bar=ttk.Frame(self.inv); bar.pack(fill='x',pady=8)
        self.search=tk.StringVar(); ttk.Entry(bar,textvariable=self.search,width=18).pack(side='left',padx=4); self.search.trace_add('write',lambda *_:self.refresh())
        for label,fn in [('Add',lambda:self.edit(False)),('Edit',lambda:self.edit(True)),('Sale',lambda:self.move('Sale')),('Shipment',lambda:self.move('Shipment')),('Archive',self.archive),('Export CSV',self.export)]: ttk.Button(bar,text=label,command=fn).pack(side='left',padx=3)
        self.it=self.tree(self.inv,['SKU','Name','Quantity','Unit cost ($)','Minimum','Target']); self.rt=self.tree(self.reorder,['SKU','Name','Quantity','Minimum','Target','Order quantity']); self.ht=self.tree(self.hist,['ID','SKU','Type','Quantity','UTC time']); self.refresh()
    def tree(self,frame,cols):
        t=ttk.Treeview(frame,columns=cols,show='headings'); scroll=ttk.Scrollbar(frame,orient='vertical',command=t.yview); t.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); t.pack(fill='both',expand=True)
        for c in cols: t.heading(c,text=c); t.column(c,width=110)
        return t
    def refresh(self):
        p=self.store.products(); r=self.store.reorders(); self.summary.config(text=f'Active products: {len(p)}    |    Units: {sum(x[2] for x in p)}    |    Inventory value: ${sum(x[2]*x[3] for x in p)/100:,.2f}    |    Reorder alerts: {len(r)}')
        for tree,rows in [(self.it,[(s,n,q,f'{c/100:.2f}',m,t) for s,n,q,c,m,t in p if self.search.get().lower() in (s+' '+n).lower()]),(self.rt,r),(self.ht,self.store.history())]:
            tree.delete(*tree.get_children())
            for row in rows: tree.insert('', 'end',values=row)
    def selected(self):
        sel=self.it.selection()
        if not sel: raise ValueError('Select a product first.')
        return self.it.item(sel[0])['values']
    def edit(self,editing):
        try: old=self.selected() if editing else ['', '',0,0,0,0]
        except ValueError as e: messagebox.showerror('StockSmart',str(e)); return
        win=tk.Toplevel(self.root); win.title('Edit product' if editing else 'Add product'); win.transient(self.root); win.grab_set(); entries=[]
        for i,(label,value) in enumerate(zip(['SKU','Name','Starting quantity','Unit cost (cents)','Reorder point','Target'],[old[0],old[1],old[2],round(float(old[3])*100),old[4],old[5]])):
            ttk.Label(win,text=label).grid(row=i,column=0,padx=10,pady=5); e=ttk.Entry(win); e.insert(0,str(value)); e.grid(row=i,column=1,padx=10,pady=5); entries.append(e)
            if editing and i in (0,2): e.configure(state='disabled')
        def save():
            try:
                v=[e.get() for e in entries]; self.store.save(v[0].strip(),v[1].strip(),*map(int,v[2:]),edit=editing); win.destroy(); self.refresh()
            except (ValueError,sqlite3.IntegrityError) as e: messagebox.showerror('Cannot save',str(e),parent=win)
        ttk.Button(win,text='Save',command=save).grid(row=6,columnspan=2,pady=10)
    def move(self,kind):
        try:
            sku=self.selected()[0]; qty=simpledialog.askinteger(kind,'Enter quantity:',parent=self.root)
            if qty is not None: self.store.move(sku,kind,qty); self.refresh()
        except ValueError as e: messagebox.showerror('Cannot record transaction',str(e))
    def archive(self):
        try:
            sku=self.selected()[0]
            if messagebox.askyesno('Archive','Archive this product? History will be retained.'): self.store.archive(sku); self.refresh()
        except ValueError as e: messagebox.showerror('Cannot archive',str(e))
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            try: self.store.export(path); messagebox.showinfo('StockSmart','Report saved.')
            except OSError as e: messagebox.showerror('Export failed',str(e))

if __name__=='__main__':
    store=Store(Path(__file__).with_name('inventory.db')); store.seed(); root=tk.Tk(); App(root,store); root.mainloop(); store.db.close()
