import { useEffect, useState } from 'react'
import { Link, Navigate, Route, Routes, useNavigate, useParams, useLocation } from 'react-router-dom'
import { FiBookOpen, FiSearch, FiShoppingCart, FiUser, FiLogOut, FiPlus, FiMessageCircle, FiMonitor, FiHeadphones, FiBriefcase, FiActivity, FiEdit3, FiGrid, FiHome } from 'react-icons/fi'
import { api } from './services/api'
import { useAuth } from './hooks/useAuth'

function Protected({ children }) {
  const { user } = useAuth()
  return user ? children : <Navigate to="/login" replace />
}

function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen,setMenuOpen]=useState(false)
  return <nav className="navbar navbar-expand-lg campus-nav sticky-top"><div className="container">
    <Link className="navbar-brand fw-bold" to="/"><span className="brand-mark"><FiBookOpen /></span> CampusMart</Link>
    <button className="navbar-toggler" type="button" aria-expanded={menuOpen} aria-controls="nav" onClick={()=>setMenuOpen(!menuOpen)}><span className="navbar-toggler-icon"/></button>
    <div className={`collapse navbar-collapse ${menuOpen?'show':''}`} id="nav"><div className="ms-auto d-flex align-items-lg-center gap-2 mt-3 mt-lg-0"><Link className="nav-link px-3" to="/products">Browse</Link>
      {user ? <><Link className="btn btn-outline-dark btn-sm" to="/sell"><FiPlus/> Sell</Link><Link className="nav-icon" to="/cart" aria-label="Cart"><FiShoppingCart/></Link><Link className="nav-link px-2" to="/orders">Orders</Link><Link className="nav-icon" to="/messages" aria-label="Messages"><FiMessageCircle/></Link><Link className="nav-icon" to="/dashboard" aria-label="Dashboard"><FiUser/></Link><button className="nav-icon border-0" onClick={()=>{logout();navigate('/')}} aria-label="Logout"><FiLogOut/></button></> : <><Link className="btn btn-outline-dark btn-sm" to="/login">Log in</Link><Link className="btn btn-campus btn-sm" to="/register">Join now</Link></>}
    </div></div>
  </div></nav>
}

const categoryIcons = {
  books: FiBookOpen, electronics: FiHeadphones, laptops: FiMonitor,
  calculators: FiGrid, stationery: FiEdit3, 'hostel essentials': FiHome,
  'sports equipment': FiActivity, 'other items': FiGrid,
}

function ProductImage({ product, detail = false }) {
  const [failed, setFailed] = useState(false)
  const image = product.images?.find(item => item.is_primary)?.image || product.images?.[0]?.image
  const Icon = categoryIcons[product.category_name?.toLowerCase()] || FiBriefcase
  if (image && !failed) {
    return <img src={image} alt={product.title} onError={() => setFailed(true)}/>
  }
  return <div className={`image-placeholder ${detail ? 'placeholder-detail' : ''}`} role="img" aria-label={`${product.category_name || 'Product'} image unavailable`}><Icon/><span>{product.category_name || 'Campus find'}</span></div>
}

function ProductCard({ product }) {
  return <article className="product-card"><Link to={`/products/${product.id}`} className="product-image"><ProductImage key={product.id} product={product}/></Link><div className="p-3"><span className="condition-badge">{product.condition?.replace('_',' ')}</span><h3><Link to={`/products/${product.id}`}>{product.title}</Link></h3><p className="text-muted mb-1">{product.category_name}</p><small className="text-muted d-block mb-2">Seller: {product.seller_name}</small><div className="d-flex justify-content-between align-items-center"><strong className="price">₹{product.price}</strong><small>{product.location || 'Campus'}</small></div><small className="text-muted">{product.quantity} available</small></div></article>
}

function Home() {
  const [products,setProducts]=useState([]), [categories,setCategories]=useState([]), [query,setQuery]=useState('')
  const navigate=useNavigate()
  useEffect(()=>{api.get('/products/?ordering=-created_at').then(r=>setProducts(r.data.results||r.data)).catch(()=>{});api.get('/categories/').then(r=>setCategories(r.data.results||r.data)).catch(()=>{})},[])
  const search=e=>{e.preventDefault();navigate(`/products?search=${encodeURIComponent(query)}`)}
  return <main><section className="hero-section"><div className="container"><div className="row align-items-center g-5"><div className="col-lg-7"><span className="eyebrow">Student-to-student marketplace</span><h1>Find what you need.<br/><em>Sell what you don't.</em></h1><p className="hero-copy">Books, tech, hostel essentials and more—available from students at your campus.</p><form className="hero-search" onSubmit={search}><FiSearch/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search for books, laptops, calculators..."/><button>Search</button></form></div><div className="col-lg-5"><div className="hero-visual"><div className="hero-badge">Safe<br/>campus deals</div><div className="visual-card"><FiBookOpen/><span>Study smarter</span></div></div></div></div></div></section>
  <section className="section"><div className="container"><div className="section-heading"><div><span className="eyebrow">Explore</span><h2>Shop by category</h2></div><Link to="/products">View all</Link></div><div className="category-grid">{categories.map(c=><Link className="category-card" key={c.id} to={`/products?category=${c.id}`}><strong>{c.name}</strong><span>Browse now</span></Link>)}</div>{!categories.length&&<p className="empty-state">Categories will appear when the catalog is set up.</p>}</div></section>
  <section className="section soft-section"><div className="container"><div className="section-heading"><div><span className="eyebrow">Fresh listings</span><h2>Recently added</h2></div></div><div className="product-grid">{products.slice(0,8).map(p=><ProductCard key={p.id} product={p}/>)}</div>{!products.length&&<div className="empty-state">No products yet. Be the first to add a listing.</div>}</div></section></main>
}

function ProductsPage() {
  const location=useLocation(), initial=new URLSearchParams(location.search)
  const [products,setProducts]=useState([]), [categories,setCategories]=useState([]), [pageInfo,setPageInfo]=useState({next:null,previous:null,count:0})
  const [loading,setLoading]=useState(true), [error,setError]=useState('')
  const [page,setPage]=useState(1)
  const [params,setParams]=useState({search:initial.get('search')||'',category:initial.get('category')||'',condition:'',min:'',max:'',ordering:'-created_at'})
  useEffect(()=>{api.get('/categories/').then(r=>setCategories(r.data.results||r.data)).catch(()=>{})},[])
  useEffect(()=>{
    const q=new URLSearchParams({page})
    if(params.search)q.set('search',params.search)
    if(params.category)q.set('category',params.category)
    if(params.condition)q.set('condition',params.condition)
    if(params.min)q.set('price__gte',params.min)
    if(params.max)q.set('price__lte',params.max)
    if(params.ordering)q.set('ordering',params.ordering)
    api.get(`/products/?${q}`).then(r=>{setProducts(r.data.results||r.data);setPageInfo({next:r.data.next||null,previous:r.data.previous||null,count:r.data.count||0})}).catch(()=>{setProducts([]);setError('Could not load products. Check the API connection and try again.')}).finally(()=>setLoading(false))
  },[params,page])
  const updateFilter=(field,value)=>{setLoading(true);setError('');setParams({...params,[field]:value});setPage(1)}
  const changePage=value=>{setLoading(true);setError('');setPage(value)}
  return <main className="container section"><div className="section-heading"><div><span className="eyebrow">Marketplace</span><h2>Browse products</h2></div></div><div className="filters"><input placeholder="Search products" value={params.search} onChange={e=>updateFilter('search',e.target.value)}/><select value={params.category} onChange={e=>updateFilter('category',e.target.value)}><option value="">All categories</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select><select value={params.condition} onChange={e=>updateFilter('condition',e.target.value)}><option value="">Any condition</option><option value="new">New</option><option value="like_new">Like New</option><option value="good">Good</option><option value="used">Used</option><option value="fair">Fair</option></select><input aria-label="Minimum price" type="number" min="0" placeholder="Min price" value={params.min} onChange={e=>updateFilter('min',e.target.value)}/><input aria-label="Maximum price" type="number" min="0" placeholder="Max price" value={params.max} onChange={e=>updateFilter('max',e.target.value)}/><select value={params.ordering} onChange={e=>updateFilter('ordering',e.target.value)}><option value="-created_at">Newest</option><option value="price">Price: Low to high</option><option value="-price">Price: High to low</option></select></div>{error&&<div className="alert alert-danger">{error}</div>}{loading?<div className="loading">Loading products...</div>:<><div className="product-grid">{products.map(p=><ProductCard key={p.id} product={p}/>)}</div>{!products.length&&<div className="empty-state">No listings match these filters.</div>}<div className="d-flex justify-content-between align-items-center mt-4"><button className="btn btn-outline-dark" disabled={!pageInfo.previous} onClick={()=>changePage(page-1)}>Previous</button><span>{pageInfo.count} listings · Page {page}</span><button className="btn btn-outline-dark" disabled={!pageInfo.next} onClick={()=>changePage(page+1)}>Next</button></div></>}</main>
}

function ProductDetail(){
 const {id}=useParams(), {user}=useAuth(), [product,setProduct]=useState(null), [error,setError]=useState('')
 useEffect(()=>{api.get(`/products/${id}/`).then(r=>setProduct(r.data)).catch(()=>setError('Product not found'))},[id])
 const cart=async()=>{if(!user)return window.location.assign('/login');try{await api.post('/cart/add/',{product:id,quantity:1});window.location.assign('/cart')}catch(e){setError(e.response?.data?.detail||'Could not add this product to your cart.')}}
 const message=async()=>{if(!user)return window.location.assign('/login');try{await api.post('/conversations/',{product:id});window.location.assign('/messages')}catch(e){setError(e.response?.data?.detail||'Could not start conversation')}}
 if(error)return <main className="container section"><div className="empty-state">{error}</div></main>
 if(!product)return <main className="container section"><div className="loading">Loading...</div></main>
 return <main className="container section"><div className="detail-grid"><div className="detail-image"><ProductImage key={product.id} product={product} detail/></div><div><span className="condition-badge">{product.condition?.replace('_',' ')}</span><h1>{product.title}</h1><div className="detail-price">₹{product.price}</div><p>{product.description}</p><p><strong>Seller:</strong> {product.seller_name}</p><p><strong>Available quantity:</strong> {product.quantity}</p><p><strong>Location:</strong> {product.location||'Campus'}</p><div className="d-flex gap-2"><button className="btn btn-campus" onClick={cart} disabled={!product.is_available}>Add to cart</button><button className="btn btn-outline-dark" onClick={message}><FiMessageCircle/> Message seller</button></div></div></div></main>
}

function AuthPage({mode}) {
 const {login,register}=useAuth(), navigate=useNavigate(), [form,setForm]=useState({username:'',email:'',password:'',first_name:'',last_name:''}), [error,setError]=useState('')
 const submit=async e=>{e.preventDefault();setError('');try{if(mode==='login')await login(form.username,form.password);else await register(form);navigate(mode==='login'?'/dashboard':'/login')}catch(e){setError(e.response?.data?.detail||'Please check your information.')}}
 return <main className="auth-page"><form className="auth-card" onSubmit={submit}><span className="brand-mark"><FiBookOpen/></span><h1>{mode==='login'?'Welcome back':'Create your account'}</h1>{error&&<div className="alert alert-danger">{error}</div>}<label>Username<input required value={form.username} onChange={e=>setForm({...form,username:e.target.value})}/></label>{mode==='register'&&<><label>Email<input type="email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label><div className="row g-2"><label className="col">First name<input value={form.first_name} onChange={e=>setForm({...form,first_name:e.target.value})}/></label><label className="col">Last name<input value={form.last_name} onChange={e=>setForm({...form,last_name:e.target.value})}/></label></div></>}<label>Password<input type="password" minLength={8} required value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label><button className="btn btn-campus w-100">{mode==='login'?'Log in':'Register'}</button><p>{mode==='login'?<>New here? <Link to="/register">Create an account</Link></>:<>Already registered? <Link to="/login">Log in</Link></>}</p></form></main>
}

function SellPage(){
 const {id}=useParams(), navigate=useNavigate()
 const [form,setForm]=useState({title:'',description:'',price:'',quantity:1,condition:'good',category:'',location:''}),[categories,setCategories]=useState([]),[image,setImage]=useState(null),[error,setError]=useState('')
 useEffect(()=>{api.get('/categories/').then(r=>setCategories(r.data.results||r.data)).catch(()=>setError('Could not load categories.'));if(id)api.get(`/products/${id}/`).then(r=>setForm({title:r.data.title,description:r.data.description,price:r.data.price,quantity:r.data.quantity??1,condition:r.data.condition,category:r.data.category,location:r.data.location||''})).catch(()=>setError('Could not load this listing.'))},[id])
 const submit=async e=>{e.preventDefault();setError('');try{const payload={...form,price:Number(form.price)};const response=id?await api.patch(`/products/${id}/`,payload):await api.post('/products/',payload);if(image){const body=new FormData();body.append('image',image);await api.post(`/products/${response.data.id}/images/`,body)}navigate('/dashboard')}catch(e){setError(e.response?.data?.detail||Object.values(e.response?.data||{}).flat().join(' ')||'Could not save listing.')}}
 return <main className="container section"><div className="form-layout"><div><span className="eyebrow">Seller center</span><h1>{id?'Edit listing':'Create a listing'}</h1></div><form className="campus-form" onSubmit={submit}>{error&&<div className="alert alert-danger">{error}</div>}<label>Title<input required value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/></label><label>Description<textarea required rows="5" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label><div className="row g-3"><label className="col-md-6">Price (₹)<input type="number" min="0" step="0.01" required value={form.price} onChange={e=>setForm({...form,price:e.target.value})}/></label><label className="col-md-6">Available quantity<input type="number" min="0" required value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})}/></label></div><div className="row g-3"><label className="col-md-6">Category<select required value={form.category} onChange={e=>setForm({...form,category:e.target.value})}><option value="">Select</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label className="col-md-6">Condition<select value={form.condition} onChange={e=>setForm({...form,condition:e.target.value})}><option value="new">New</option><option value="like_new">Like New</option><option value="good">Good</option><option value="used">Used</option><option value="fair">Fair</option></select></label></div><label>Campus / Location<input value={form.location} onChange={e=>setForm({...form,location:e.target.value})}/></label><label>Product image (optional, max 5 MB)<input type="file" accept="image/*" onChange={e=>setImage(e.target.files?.[0]||null)}/></label><button className="btn btn-campus">{id?'Save changes':'Publish listing'}</button></form></div></main>
}

function CartPage(){
 const [cart,setCart]=useState(null),[error,setError]=useState('')
 const load=()=>api.get('/cart/').then(r=>setCart(r.data)).catch(()=>setError('Could not load cart'))
 useEffect(()=>{load()},[])
 const update=async(id,quantity)=>{try{const response=await api.patch(`/cart/item/${id}/`,{quantity});setCart(response.data);setError('')}catch(e){setError(e.response?.data?.detail||'Could not update your cart.')}}
 const remove=async id=>{try{const response=await api.delete(`/cart/item/${id}/`);setCart(response.data);setError('')}catch{setError('Could not remove this item.')}}
 const checkout=async()=>{try{await api.post('/orders/',{});window.location.assign('/orders')}catch(e){setError(e.response?.data?.detail||'Checkout failed')}}
 return <main className="container section"><span className="eyebrow">Your cart</span><h1>Shopping cart</h1>{error&&<div className="alert alert-danger">{error}</div>}{!cart?.items?.length?<div className="empty-state">Your cart is empty. <Link to="/products">Browse products</Link></div>:<div className="cart-layout"><div className="cart-items">{cart.items.map(i=><div className="cart-item" key={i.id}><div><strong>{i.product_title}</strong><div>₹{i.product_price} each</div><small className="text-muted">{i.product_quantity} available</small><div className="d-flex align-items-center gap-2 mt-2"><button className="btn btn-outline-dark btn-sm" aria-label="Decrease quantity" disabled={i.quantity<=1} onClick={()=>update(i.id,i.quantity-1)}>−</button><span>{i.quantity}</span><button className="btn btn-outline-dark btn-sm" aria-label="Increase quantity" disabled={i.quantity>=i.product_quantity} onClick={()=>update(i.id,i.quantity+1)}>+</button></div></div><button className="btn btn-link text-danger" onClick={()=>remove(i.id)}>Remove</button></div>)}</div><aside className="cart-summary"><h3>Summary</h3><div className="d-flex justify-content-between"><span>Total</span><strong>₹{cart.total}</strong></div><button className="btn btn-campus w-100 mt-3" onClick={checkout}>Place order</button></aside></div>}</main>
}

function MessagesPage(){
 const [conversations,setConversations]=useState([]),[selected,setSelected]=useState(null),[message,setMessage]=useState(''),[error,setError]=useState('')
 const load=()=>api.get('/conversations/').then(r=>{const rows=r.data.results||r.data;setConversations(rows);setSelected(current=>current?rows.find(c=>c.id===current.id)||null:rows[0]||null)}).catch(()=>setError('Could not load messages.'))
 useEffect(()=>{load()},[])
 const send=async e=>{e.preventDefault();if(!selected||!message.trim())return;try{await api.post(`/conversations/${selected.id}/send/`,{content:message});setMessage('');setError('');await load()}catch(e){setError(e.response?.data?.detail||'Could not send this message.')}}
 return <main className="container section"><span className="eyebrow">Inbox</span><h1>Messages</h1>{error&&<div className="alert alert-danger">{error}</div>}{conversations.length?<div className="message-layout"><div className="conversation-list">{conversations.map(c=><button className={`conversation-select ${selected?.id===c.id?'active':''}`} key={c.id} onClick={()=>setSelected(c)}>{c.product_title}</button>)}</div>{selected&&<section className="message-thread"><h2>{selected.product_title}</h2><div className="thread-messages">{selected.messages?.map(m=><p key={m.id}><b>{m.sender_name}:</b> {m.content}</p>)}</div><form onSubmit={send} className="d-flex gap-2"><input className="form-control" value={message} maxLength="5000" onChange={e=>setMessage(e.target.value)} placeholder="Write a message..." required/><button className="btn btn-campus">Send</button></form></section>}</div>:<div className="empty-state">No conversations yet. Contact a seller from a product page.</div>}</main>
}

function Dashboard(){
 const [stats,setStats]=useState(null),[profile,setProfile]=useState(null),[products,setProducts]=useState([]),[error,setError]=useState('')
 const loadProducts=()=>api.get('/products/mine/').then(r=>setProducts(r.data.results||r.data)).catch(()=>setError('Could not load your listings.'))
 useEffect(()=>{api.get('/dashboard/').then(r=>setStats(r.data)).catch(()=>setError('Could not load dashboard statistics.'));api.get('/profile/').then(r=>setProfile(r.data)).catch(()=>setError('Could not load your profile.'));loadProducts()},[])
 const remove=async id=>{try{await api.delete(`/products/${id}/`);await loadProducts()}catch(e){setError(e.response?.data?.detail||'Could not delete listing.')}}
 return <main className="container section"><span className="eyebrow">Personal dashboard</span><h1>Hello, {profile?.first_name||profile?.username||'Student'}</h1>{error&&<div className="alert alert-danger">{error}</div>}<div className="dashboard-grid">{stats&&Object.entries(stats).map(([key,value])=><div className="stat-card" key={key}><strong>{value}</strong><span>{key.replaceAll('_',' ')}</span></div>)}</div><div className="dashboard-actions"><Link className="btn btn-campus" to="/sell">Add new listing</Link><Link className="btn btn-outline-dark" to="/products">Browse marketplace</Link><Link className="btn btn-outline-dark" to="/orders">View orders</Link></div><div className="section-heading mt-5"><div><span className="eyebrow">Seller center</span><h2>My listings</h2></div></div>{products.length?<div className="product-grid">{products.map(p=><article className="product-card p-3" key={p.id}><strong>{p.title}</strong><span>{p.is_available?'Available':'Unavailable'} · Rs. {p.price}</span><div className="d-flex gap-2 mt-3"><Link className="btn btn-outline-dark btn-sm" to={`/sell/${p.id}`}>Edit</Link><button className="btn btn-outline-danger btn-sm" onClick={()=>remove(p.id)}>Delete</button></div></article>)}</div>:<div className="empty-state">You have no listings yet.</div>}</main>
}

function OrdersPage(){
 const {user}=useAuth(),[orders,setOrders]=useState([]),[error,setError]=useState(''),[ratings,setRatings]=useState({})
 const load=()=>api.get('/orders/').then(r=>setOrders(r.data.results||r.data)).catch(()=>setError('Could not load order history.'))
 useEffect(()=>{load()},[])
 const updateStatus=async(order,status)=>{try{await api.patch(`/orders/${order.id}/`,{status});await load()}catch(e){setError(e.response?.data?.detail||'Could not update order status.')}}
 const submitReview=async(e,order)=>{e.preventDefault();const values=ratings[order.id]||{rating:5,comment:''};try{await api.post('/reviews/',{order:order.id,...values});await load()}catch(e){setError(e.response?.data?.detail||Object.values(e.response?.data||{}).flat().join(' ')||'Could not submit review.')}}
 return <main className="container section"><span className="eyebrow">Your marketplace activity</span><h1>Orders</h1>{error&&<div className="alert alert-danger">{error}</div>}{orders.length?orders.map(order=><article className="order-card" key={order.id}><div className="d-flex justify-content-between flex-wrap gap-2"><h2>Order #{order.id}</h2><span className="condition-badge">{order.status}</span></div><p>Total: <strong>Rs. {order.total}</strong></p>{order.items.map(item=><div className="order-line" key={item.id}>{item.product_title} · {item.quantity} × Rs. {item.price}</div>)}<div className="d-flex gap-2 mt-3">{order.buyer===user?.id&&order.status==='pending'&&<button className="btn btn-outline-danger btn-sm" onClick={()=>updateStatus(order,'cancelled')}>Cancel order</button>}{order.seller_ids?.includes(user?.id)&&order.status==='pending'&&<button className="btn btn-campus btn-sm" onClick={()=>updateStatus(order,'confirmed')}>Confirm sale</button>}{order.seller_ids?.includes(user?.id)&&order.status==='confirmed'&&<button className="btn btn-campus btn-sm" onClick={()=>updateStatus(order,'completed')}>Mark completed</button>}</div>{order.buyer===user?.id&&order.status==='completed'&&!order.review_id&&<form className="review-form mt-3" onSubmit={e=>submitReview(e,order)}><strong>Review this seller</strong><div className="d-flex gap-2 mt-2"><select value={ratings[order.id]?.rating||5} onChange={e=>setRatings({...ratings,[order.id]:{...(ratings[order.id]||{rating:5,comment:''}),rating:Number(e.target.value)}})}>{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} stars</option>)}</select><input className="form-control" placeholder="Optional comment" value={ratings[order.id]?.comment||''} onChange={e=>setRatings({...ratings,[order.id]:{...(ratings[order.id]||{rating:5,comment:''}),comment:e.target.value}})}/><button className="btn btn-outline-dark">Submit</button></div></form>}{order.review_id&&<p className="mt-3 mb-0">Review submitted.</p>}</article>):<div className="empty-state">No orders yet. Orders you buy or sell will appear here.</div>}</main>
}

export default function MarketplaceApp(){
 return <><Navbar/><Routes><Route path="/" element={<Home/>}/><Route path="/products" element={<ProductsPage/>}/><Route path="/products/:id" element={<ProductDetail/>}/><Route path="/login" element={<AuthPage mode="login"/>}/><Route path="/register" element={<AuthPage mode="register"/>}/><Route path="/sell" element={<Protected><SellPage/></Protected>}/><Route path="/sell/:id" element={<Protected><SellPage/></Protected>}/><Route path="/cart" element={<Protected><CartPage/></Protected>}/><Route path="/orders" element={<Protected><OrdersPage/></Protected>}/><Route path="/messages" element={<Protected><MessagesPage/></Protected>}/><Route path="/dashboard" element={<Protected><Dashboard/></Protected>}/><Route path="*" element={<Navigate to="/" replace/>}/></Routes><footer><div className="container d-flex justify-content-between"><strong>CampusMart</strong><span>Built for campus communities</span></div></footer></>
}
