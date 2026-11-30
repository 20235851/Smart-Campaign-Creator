import os
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from sqlalchemy import or_
from services.dataset_service import import_shopify_products
from services.agent_service import run_campaign_agents
from services.video_service import make_video

ROOT = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "change-this-secret-key"),
    SQLALCHEMY_DATABASE_URI="sqlite:///" + os.path.join(ROOT, "campaigns.db"),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,
)
UP = os.path.join(ROOT, "static", "uploads")
VD = os.path.join(ROOT, "static", "videos")
os.makedirs(UP, exist_ok=True)
os.makedirs(VD, exist_ok=True)
db = SQLAlchemy(app)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(160), default="")
    price = db.Column(db.String(80), default="")
    image = db.Column(db.String(500), default="")
    dataset_source = db.Column(db.String(200), default="Manual")
    external_id = db.Column(db.String(200), unique=True)
    brand = db.Column(db.String(200), default="")


class Campaign(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    name = db.Column(db.String(200))
    style = db.Column(db.String(80))
    script = db.Column(db.Text)
    caption = db.Column(db.Text)
    video = db.Column(db.String(255), default="")
    agent_results = db.Column(db.Text, default="")
    created = db.Column(db.DateTime, default=datetime.utcnow)
    product = db.relationship("Product")


with app.app_context():
    db.create_all()
    # Add columns safely to databases created by the earlier starter version.
    from sqlalchemy import inspect, text
    columns = {c["name"] for c in inspect(db.engine).get_columns("product")}
    for name, sql_type in [
        ("dataset_source", "VARCHAR(200) DEFAULT 'Manual'"),
        ("external_id", "VARCHAR(200)"),
        ("brand", "VARCHAR(200) DEFAULT ''"),
    ]:
        if name not in columns:
            with db.engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE product ADD COLUMN {name} {sql_type}"))
    campaign_columns = {c["name"] for c in inspect(db.engine).get_columns("campaign")}
    if "agent_results" not in campaign_columns:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE campaign ADD COLUMN agent_results TEXT DEFAULT ''"))


@app.route("/")
def home():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    products_query = Product.query
    if query:
        term = f"%{query}%"
        products_query = products_query.filter(or_(
            Product.title.ilike(term), Product.description.ilike(term),
            Product.category.ilike(term), Product.brand.ilike(term)
        ))
    if category:
        products_query = products_query.filter(Product.category == category)
    products = products_query.order_by(Product.title.asc()).limit(120).all()
    categories = [r[0] for r in db.session.query(Product.category).filter(
        Product.category != "").distinct().order_by(Product.category).limit(100).all()]
    campaigns = Campaign.query.order_by(Campaign.id.desc()).limit(12).all()
    total_products = Product.query.count()
    dataset_products = Product.query.filter(Product.dataset_source.like("%Shopify%")).count()
    return render_template("index.html", products=products, campaigns=campaigns,
                           categories=categories, query=query, selected_category=category,
                           total_products=total_products, dataset_products=dataset_products)


@app.route("/products/add", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Please enter a product name.")
            return redirect(url_for("add_product"))
        image_name = ""
        uploaded = request.files.get("image")
        if uploaded and uploaded.filename:
            safe_name = secure_filename(uploaded.filename)
            ext = os.path.splitext(safe_name)[1].lower()
            if ext not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
                flash("Please upload a PNG, JPG, JPEG, WEBP or GIF product image.")
                return redirect(url_for("add_product"))
            image_name = f"product_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}{ext}"
            uploaded.save(os.path.join(UP, image_name))
        product = Product(
            title=title,
            description=request.form.get("description", "").strip(),
            category=request.form.get("category", "").strip(),
            brand=request.form.get("brand", "").strip(),
            price=request.form.get("price", "").strip(),
            image=image_name,
            dataset_source="User added",
        )
        db.session.add(product)
        db.session.commit()
        flash("Product added. You can now create a campaign with it.")
        return redirect(url_for("home"))
    return render_template("add_product.html")


@app.post("/dataset/import")
def import_dataset():
    try:
        count = import_shopify_products(db.session, Product, limit=250)
        flash(f"Dataset import complete: {count} new products imported from Shopify Product Catalogue.")
    except Exception as exc:
        flash(f"Dataset import failed: {exc}")
    return redirect(url_for("home"))


@app.route("/campaign/new", methods=["GET"])
def campaign_setup():
    products = Product.query.order_by(Product.title.asc()).all()
    selected_product_id = request.args.get("product_id", type=int)
    if selected_product_id and not Product.query.get(selected_product_id):
        selected_product_id = None
    return render_template(
        "campaign_setup.html",
        products=products,
        selected_product_id=selected_product_id,
    )


@app.post("/campaign")
def create_campaign():
    product_id = request.form.get("product_id", type=int)
    product = db.session.get(Product, product_id) if product_id else None
    if product is None:
        flash("Please select a valid product before creating a campaign.")
        return redirect(url_for("home"))

    style = request.form.get("style", "Product Showcase").strip() or "Product Showcase"
    name = request.form.get("name", "").strip() or f"{product.title} campaign"

    # Save the campaign first. If video rendering fails, the generated copy and
    # agent output remain available instead of being rolled back and lost.
    try:
        agents = run_campaign_agents(product, style)
        campaign = Campaign(
            product=product,
            name=name,
            style=style,
            script=agents.get("script", ""),
            caption=agents.get("caption", ""),
            agent_results=agents.get("agent_results", "[]"),
            video="",
        )
        db.session.add(campaign)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        app.logger.exception("Campaign agent stage failed")
        flash(f"Campaign creation failed during the AI agent stage: {exc}")
        return redirect(url_for("home"))

    try:
        video_name = make_video(
            product, campaign, UP, VD, agents.get("design", {})
        )
        campaign.video = video_name
        db.session.commit()
        flash("Campaign created and video generated successfully.")
    except Exception as exc:
        db.session.rollback()
        app.logger.exception("Campaign video rendering failed")
        # Reload the already-saved campaign and leave its script/agent results intact.
        campaign = db.session.get(Campaign, campaign.id)
        if campaign is not None:
            campaign.video = ""
            db.session.commit()
        flash(
            "Your campaign and AI content were saved, but video rendering failed. "
            f"Reason: {exc}"
        )

    return redirect(url_for("detail", cid=campaign.id))


@app.route("/campaign/<int:cid>")
def detail(cid):
    campaign = Campaign.query.get_or_404(cid)
    try:
        agent_steps = json.loads(campaign.agent_results or "[]")
    except (TypeError, ValueError):
        agent_steps = []
    return render_template("campaign.html", c=campaign, agent_steps=agent_steps)


@app.route("/uploads/<path:name>")
def uploads(name):
    return send_from_directory(UP, name)


@app.route("/videos/<path:name>")
def videos(name):
    return send_from_directory(VD, name)


if __name__ == "__main__":
    app.run(debug=True)
