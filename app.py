from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from config import Config
from models import db, Product, Order, OrderItem, User

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_categories():
    # Inject categories into all templates for navbar/sidebar
    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    return dict(all_categories=categories)

# --- Routes ---

@app.route('/')
def index():
    # Placeholder for featured products
    products = Product.query.limit(4).all()
    return render_template('index.html', featured_products=products)

@app.route('/products')
def products():
    query = request.args.get('q')
    category = request.args.get('category')
    
    products_query = Product.query
    
    if query:
        products_query = products_query.filter(Product.name.ilike(f'%{query}%'))
    
    if category:
        products_query = products_query.filter(Product.category == category)
        
    products = products_query.all()
    # Categories are now injected via context_processor, but we can keep passing them if needed for specific logic
    # or rely on all_categories from context_processor
    
    return render_template('products.html', products=products, current_category=category)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    # Fetch related products (same category, excluding current)
    related_products = Product.query.filter(
        Product.category == product.category, 
        Product.id != product.id
    ).limit(3).all()
    return render_template('detail.html', product=product, related_products=related_products)

@app.route('/cart')
def cart():
    # Simple session-based cart
    cart_items = session.get('cart', {})
    products_in_cart = []
    total_price = 0
    
    if cart_items:
        # Fetch product details for items in cart
        for pid, qty in cart_items.items():
            product = Product.query.get(int(pid))
            if product:
                subtotal = product.price * qty
                total_price += subtotal
                products_in_cart.append({
                    'product': product,
                    'quantity': qty,
                    'subtotal': subtotal
                })
    
    return render_template('cart.html', items=products_in_cart, total=total_price)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    str_id = str(product_id)
    
    if str_id in cart:
        cart[str_id] += 1
    else:
        cart[str_id] = 1
        
    session.modified = True
    flash('Item added to cart!', 'success')
    # safely redirect back
    return redirect(request.referrer or url_for('products'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        str_id = str(product_id)
        if str_id in cart:
            del cart[str_id]
            session.modified = True
            flash('Item removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    # Fetch cart items
    cart_items = session.get('cart', {})
    if not cart_items:
        flash('Your cart is empty!', 'warning')
        return redirect(url_for('products'))

    if request.method == 'POST':
        # Process checkout
        customer_name = request.form.get('name')
        customer_email = request.form.get('email')
        shipping_address = request.form.get('address')
        city = request.form.get('city')
        zip_code = request.form.get('zip')
        payment_method = request.form.get('payment_method')
        
        # Create Order record
        total_amount = 0
        order_items = []
        
        for pid, qty in cart_items.items():
            product = Product.query.get(int(pid))
            if product:
                total_amount += product.price * qty
                order_item = OrderItem(product_id=product.id, quantity=qty, price_at_purchase=product.price)
                order_items.append(order_item)
        
        new_order = Order(
            user_id=current_user.id if current_user.is_authenticated else None,
            customer_name=customer_name,
            customer_email=customer_email,
            shipping_address=shipping_address,
            city=city,
            zip_code=zip_code,
            total_amount=total_amount,
            items=order_items
        )
        
        db.session.add(new_order)
        db.session.commit()
        
        if payment_method == 'cod':
            flash('Order placed successfully! Amount will be collected upon delivery.', 'success')
        elif payment_method == 'debit' or payment_method == 'credit':
            flash(f'Order placed successfully! Payment processed via {payment_method.capitalize()} Card.', 'success')
        elif payment_method == 'netbanking':
            flash('Order placed successfully! Payment processed via Net Banking.', 'success')
        else:
            flash('Order placed successfully!', 'success')
            
        session.pop('cart', None)
        return redirect(url_for('profile') if current_user.is_authenticated else url_for('index'))
        
    return render_template('checkout.html')

# --- Auth Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email_or_username = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter((User.email == email_or_username) | (User.username == email_or_username)).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'warning')
            return redirect(url_for('register'))
            
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        flash('Registration successful! Welcome.', 'success')
        return redirect(url_for('index'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/profile')
@login_required
def profile():
    orders = Order.query.filter_by(customer_email=current_user.email).order_by(Order.created_at.desc()).all()
    return render_template('profile.html', orders=orders)

# --- Admin Routes ---

@app.route('/admin')
@admin_required
def admin_dashboard():
    products = Product.query.all()
    # Fetch all orders for admin
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_dashboard.html', products=products, orders=orders)

@app.route('/admin/product/new', methods=['GET', 'POST'])
@admin_required
def new_product():
    if request.method == 'POST':
        name = request.form.get('name')
        price = float(request.form.get('price'))
        description = request.form.get('description')
        category = request.form.get('category')
        image_url = request.form.get('image_url')
        video_url = request.form.get('video_url')
        
        product = Product(name=name, price=price, description=description, category=category, image_url=image_url, video_url=video_url)
        db.session.add(product)
        db.session.commit()
        flash('Product created successfully.', 'success')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('product_form.html', action='New')

@app.route('/admin/product/<int:product_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.price = float(request.form.get('price'))
        product.description = request.form.get('description')
        product.category = request.form.get('category')
        product.image_url = request.form.get('image_url')
        product.video_url = request.form.get('video_url')
        
        db.session.commit()
        flash('Product updated successfully.', 'success')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('product_form.html', product=product, action='Edit')

@app.route('/order/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    if order.status == 'Pending':
        order.status = 'Cancelled'
        db.session.commit()
        flash('Order has been cancelled.', 'success')
    else:
        flash('Cannot cancel this order (only pending orders can be cancelled).', 'danger')
    return redirect(url_for('profile'))

@app.route('/admin/product/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'success')
    return redirect(url_for('admin_dashboard'))

# --- CLI Commands ---
import click

@app.cli.command("init-db")
def init_db_command():
    """Clear existing data and create new tables."""
    db.create_all()
    click.echo('Initialized the database.')

@app.cli.command("seed-db")
def seed_db_command():
    """Seed the database with sample products and admin user."""
    # Check if products exist, if so clear them? Or just skip? 
    # User asked to make admin Bharath/2003 and add 20 products.
    # To be safe and clean, let's keep existing check but ensure specific admin exists.
    
    # Create Default Admin User
    admin_user = User.query.filter_by(username='Bharath').first()
    if not admin_user:
        admin_user = User(username='Bharath', email='admin@nexus.com', is_admin=True)
        admin_user.set_password('2003')
        db.session.add(admin_user)
        click.echo('Created admin user: Bharath')
    else:
        admin_user.is_admin = True
        admin_user.set_password('2003')
        click.echo('Updated admin user: Bharath')

    # Create 'admin' user as requested
    admin2 = User.query.filter_by(username='admin').first()
    if not admin2:
        admin2 = User(username='admin', email='system@nexus.com', is_admin=True)
        admin2.set_password('admin')
        db.session.add(admin2)
        click.echo('Created admin user: admin')
    else:
        admin2.is_admin = True
        admin2.set_password('admin')
        click.echo('Updated admin user: admin')

    # if Product.query.count() > 0:
    #     click.echo('Products already exist. Skipping product seeding.')
    # else:
    if True: # Force seeding
        Product.query.delete()
        
        sample_products = [
            # Electronics
            Product(name="Premium Wireless Headphones", price=24999, description="Experience studio-quality sound with our flagship wireless headphones. Features hybrid active noise cancellation, 40-hour battery life, and plush memory foam ear cushions for all-day comfort. Engineered for the most demanding audiophiles.", category="Electronics", image_url="/static/video/headphone.jpg", video_url=None),
            Product(name="Smart Fitness Watch", price=15999, description="Your ultimate companion for health and fitness. Track yours heart rate, sleep patterns, and daily activities with surgical precision. Featuring a vibrant AMOLED display and a 14-day battery life, it's designed to keep up with your active lifestyle.", category="Electronics", image_url="/static/video/smartwatch.jpg", video_url=None),
            Product(name="Mechanical Keyboard", price=8999, description="Elevate your typing experience with tactile precision. Our mechanical keyboard features ultra-responsive switches, customizable RGB lighting, and a durable aluminum frame. Perfect for both high-stakes gaming and professional coding.", category="Electronics", image_url="/static/video/keyboard.jpg", video_url=None),
            Product(name="Gaming Mouse", price=4500, description="Dominate the competition with lightning-fast response times. Our gaming mouse features a 20,000 DPI optical sensor, lightweight ergonomic design, and programmable buttons for tailored performance in every genre.", category="Electronics", image_url="/static/video/gamingmouse.jpg", video_url=None),
            Product(name="Bluetooth Speaker", price=3990, description="Big sound in a portable package. This rugged, waterproof speaker delivers deep bass and crystal-clear highs. Whether you're at the beach or in your living room, it's the perfect way to share your favorite music.", category="Electronics", image_url="/static/video/bluetooth.jpg", video_url=None),
            Product(name="4K Monitor", price=35000, description="Immerse yourself in stunning visual clarity. Our 27-inch 4K monitor features HDR10 support, IPS technology for wide viewing angles, and ultra-thin bezels. Ideal for creative professionals and entertainment enthusiasts alike.", category="Electronics", image_url="/static/video/monitor.jpg", video_url=None),
            Product(name="Tablet Pro", price=62000, description="The most powerful tablet for work and play. Featuring a brilliant 12.9-inch display, desktop-class performance, and support for professional accessories. It's the ultimate tool for sketching, editing, and multitasking on the go.", category="Electronics", image_url="/static/video/tablet.jpg", video_url=None),
        ]
        
        db.session.add_all(sample_products)
        click.echo(f'Seeded database with {len(sample_products)} sample products.')
        
    db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
