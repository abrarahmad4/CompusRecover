"""
CampusRecover - Database Seed Script
Populates the database with 20 fictional, realistic campus lost-and-found listings
and sample ownership claims for testing and demonstration.
All names, items, and campus locations are completely fictional.
Safe to rerun multiple times without generating duplicate entries.
Usage:
    python seed_data.py
"""

from datetime import date, timedelta, datetime, timezone
from backend import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.item import Item
from backend.models.claim import Claim


def seed_database(app=None):
    if app is None:
        app = create_app()
    with app.app_context():
        print("Starting safe database seeding...")

        # 1. Create fictional campus users
        fictional_users_data = [
            {"name": "Alex Rivera", "email": "alex.rivera@fictional.campus.edu", "role": "student"},
            {"name": "Jordan Lee", "email": "jordan.lee@fictional.campus.edu", "role": "student"},
            {"name": "Morgan Taylor", "email": "morgan.taylor@fictional.campus.edu", "role": "student"},
            {"name": "Casey Kim", "email": "casey.kim@fictional.campus.edu", "role": "staff"},
            {"name": "Riley Chen", "email": "riley.chen@fictional.campus.edu", "role": "student"},
            {"name": "Samira Patel", "email": "samira.patel@fictional.campus.edu", "role": "student"},
        ]

        users_by_email = {}
        for udata in fictional_users_data:
            user = User.query.filter_by(email=udata["email"]).first()
            if not user:
                user = User(
                    name=udata["name"],
                    email=udata["email"],
                    role=udata["role"]
                )
                user.set_password("FictionalPass123!")
                db.session.add(user)
                db.session.commit()
                print(f"  + Created sample user: {user.name} ({user.email})")
            users_by_email[udata["email"]] = user

        # 2. Define exactly 20 diverse fictional sample items covering standard campus categories
        today = date.today()
        sample_items = [
            {
                "title": "Blue Dell Inspiron Laptop 15-inch",
                "category": "laptop",
                "location": "Main Library - 2nd Floor Study Room 204",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=2),
                "description": "Silver Dell Inspiron 15 with blue protective sleeve. Contains stickers for Python and robotics club on the back cover.",
                "reporter_email": "alex.rivera@fictional.campus.edu"
            },
            {
                "title": "Apple iPhone 14 in Clear Case",
                "category": "phone",
                "location": "Campus Cafeteria - Booth near East Entrance",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=1),
                "description": "Black iPhone 14 with a clear case and cracked screen protector. Lockscreen shows a golden retriever dog.",
                "reporter_email": "casey.kim@fictional.campus.edu"
            },
            {
                "title": "Found Student University ID Card",
                "category": "ID card",
                "location": "Engineering Block - Lecture Hall 101",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=3),
                "description": "University Student ID card found on row 4 seat. For privacy, full student name and ID numbers are hidden. Real owner please claim with student ID verification.",
                "reporter_email": "casey.kim@fictional.campus.edu"
            },
            {
                "title": "North Face Black Surge Backpack",
                "category": "bag",
                "location": "Student Recreation Gym - Bench 3",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=4),
                "description": "Standard black North Face backpack. Contains spiral notebooks for Calculus II and organic chemistry lecture notes.",
                "reporter_email": "jordan.lee@fictional.campus.edu"
            },
            {
                "title": "Calculus: Early Transcendentals 8th Edition",
                "category": "books",
                "location": "Math Building - Ground Floor Study Lounge",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=5),
                "description": "Hardcover calculus textbook with several sticky notes marking chapters 4 and 5. Yellow highlighter on problem sets.",
                "reporter_email": "morgan.taylor@fictional.campus.edu"
            },
            {
                "title": "Hydro Flask 32oz Mustard Yellow Water Bottle",
                "category": "bottle",
                "location": "Science Complex - Biology Lab B2",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=1),
                "description": "Bright yellow Hydro Flask bottle with a black straw lid. Has a small dent on the bottom rim and an outdoor mountain sticker.",
                "reporter_email": "samira.patel@fictional.campus.edu"
            },
            {
                "title": "Keychain with 3 Brass Keys and Blue Honda Fob",
                "category": "keys",
                "location": "Parking Lot C - Row 4 walkway",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=2),
                "description": "Set of 3 keys on a braided red lanyard with a 2-button Honda car key fob.",
                "reporter_email": "casey.kim@fictional.campus.edu"
            },
            {
                "title": "Sony WH-1000XM4 Noise Canceling Headphones",
                "category": "earphones",
                "location": "Central Library - 3rd Floor Silent Reading Area",
                "item_type": "lost",
                "status": "claimed",
                "date_lost_or_found": today - timedelta(days=3),
                "description": "Midnight blue over-ear Sony wireless headphones in a black hardshell carrying case with charging cable.",
                "reporter_email": "riley.chen@fictional.campus.edu"
            },
            {
                "title": "Columbia Navy Blue Fleece Zip Jacket (Size L)",
                "category": "clothing",
                "location": "Auditorium Main Stage - Row G Seat 12",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=6),
                "description": "Navy blue fleece sweater with grey zipper accents. Left pocket has a pack of gum.",
                "reporter_email": "jordan.lee@fictional.campus.edu"
            },
            {
                "title": "TI-84 Plus CE Graphing Calculator in Mint Green",
                "category": "other",
                "location": "Engineering Lab 210",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=2),
                "description": "Mint green graphing calculator with transparent slide cover. Name initials 'AR' etched lightly on the battery cover.",
                "reporter_email": "alex.rivera@fictional.campus.edu"
            },
            {
                "title": "Apple AirPods Pro (2nd Gen) in White Case",
                "category": "earphones",
                "location": "Campus Transit Center Bus Stop 2",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=1),
                "description": "White AirPods charging case with small silicone wrist lanyard. Left earbud has tiny scratch near the speaker mesh.",
                "reporter_email": "morgan.taylor@fictional.campus.edu"
            },
            {
                "title": "Grey Canvas Tote Bag with Art Supplies",
                "category": "bag",
                "location": "Fine Arts Studio - Room 14",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=4),
                "description": "Beige tote bag with floral print containing Faber-Castell sketch pencils, kneaded eraser, and a black moleskine sketchbook.",
                "reporter_email": "samira.patel@fictional.campus.edu"
            },
            {
                "title": "Samsung Galaxy S22 Ultra (Phantom Black)",
                "category": "phone",
                "location": "Chemistry Lecture Hall 3",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=2),
                "description": "Black Galaxy S22 with S-Pen intact. Black Spigen rugged case. Phone battery was around 20% when lost.",
                "reporter_email": "riley.chen@fictional.campus.edu"
            },
            {
                "title": "Found Staff University ID Badge with Blue Clip",
                "category": "ID card",
                "location": "Administration Building - 1st Floor Hallway",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=3),
                "description": "Staff ID badge with RFID proximity chip and clip. Full name and employee badge ID concealed for privacy. Owner please submit claim.",
                "reporter_email": "alex.rivera@fictional.campus.edu"
            },
            {
                "title": "Lenovo ThinkPad X1 Carbon 14-inch Laptop",
                "category": "laptop",
                "location": "Computer Science Lab 402",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=1),
                "description": "Matte black Lenovo ThinkPad with classic red TrackPoint. Found plugged into workstation desk 18.",
                "reporter_email": "casey.kim@fictional.campus.edu"
            },
            {
                "title": "Thermal Stainless Steel Coffee Tumbler (Black 16oz)",
                "category": "bottle",
                "location": "Student Union - Fireside Study Area",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=5),
                "description": "Black matte travel coffee mug with flip-top leak-proof lid. Brand logo is Contigo.",
                "reporter_email": "jordan.lee@fictional.campus.edu"
            },
            {
                "title": "Brown Leather Bi-fold Wallet",
                "category": "other",
                "location": "Track and Field Bleachers",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=7),
                "description": "Brown leather wallet. Contains bus pass, gift card, and sentimental family photo. Cash can be kept if returned safely.",
                "reporter_email": "morgan.taylor@fictional.campus.edu"
            },
            {
                "title": "Grey Champion Hooded Sweatshirt (Size M)",
                "category": "clothing",
                "location": "Student Commons - Ping Pong Area",
                "item_type": "found",
                "status": "resolved",
                "date_lost_or_found": today - timedelta(days=8),
                "description": "Heather grey Champion hoodie with maroon university crest on the chest. Handed over to rightful student owner.",
                "reporter_email": "alex.rivera@fictional.campus.edu"
            },
            {
                "title": "Jansport Maroon Student Backpack",
                "category": "bag",
                "location": "Architecture Hall - Drafting Studio Room 201",
                "item_type": "found",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=1),
                "description": "Classic maroon canvas Jansport backpack with brown leather bottom. Front utility pocket contains wooden drafting pencils and an architect scale ruler.",
                "reporter_email": "samira.patel@fictional.campus.edu"
            },
            {
                "title": "Fundamentals of Physics 11th Edition Textbook",
                "category": "books",
                "location": "Physics Department Reading Room - Table 5",
                "item_type": "lost",
                "status": "open",
                "date_lost_or_found": today - timedelta(days=3),
                "description": "Hardcover physics textbook by Halliday & Resnick. Contains yellow sticky notes on electromagnetism chapters and formulas handwritten on page 42.",
                "reporter_email": "jordan.lee@fictional.campus.edu"
            }
        ]

        created_items = 0
        items_by_title = {}

        for item_data in sample_items:
            existing = Item.query.filter_by(title=item_data["title"]).first()
            if not existing:
                reporter = users_by_email[item_data["reporter_email"]]
                item = Item(
                    title=item_data["title"],
                    category=item_data["category"],
                    location=item_data["location"],
                    date_lost_or_found=item_data["date_lost_or_found"],
                    description=item_data["description"],
                    item_type=item_data["item_type"],
                    status=item_data["status"],
                    reporter_id=reporter.id
                )
                db.session.add(item)
                db.session.commit()
                created_items += 1
                items_by_title[item.title] = item
            else:
                items_by_title[existing.title] = existing

        print(f"  + Seeded {created_items} new fictional items (Total sample items in DB: {len(sample_items)})")

        # 3. Add sample ownership claims to demonstrate claim workflow
        sample_claims_data = [
            {
                "item_title": "Sony WH-1000XM4 Noise Canceling Headphones",
                "claimant_email": "alex.rivera@fictional.campus.edu",
                "verification_details": "The headphones have serial number ending in 8842. The Bluetooth device name is set to 'Alex_SonyXM4'. In the pocket of the black case is a gold 3.5mm airplane adapter.",
                "contact_info": "alex.rivera@fictional.campus.edu (Phone: 555-0182)",
                "status": "approved",
                "reviewer_notes": "Serial number matched device box receipt. Coordinating handover at library front desk."
            },
            {
                "item_title": "Found Student University ID Card",
                "claimant_email": "morgan.taylor@fictional.campus.edu",
                "verification_details": "My name is Morgan Taylor. Card photo shows me wearing dark green glasses. My major listed on the department is Environmental Science.",
                "contact_info": "morgan.taylor@fictional.campus.edu",
                "status": "pending",
                "reviewer_notes": None
            },
            {
                "item_title": "Grey Champion Hooded Sweatshirt (Size M)",
                "claimant_email": "samira.patel@fictional.campus.edu",
                "verification_details": "The left sleeve has a tiny stitched repair on the cuff, and the tag has 'SP' written in blue Sharpie.",
                "contact_info": "samira.patel@fictional.campus.edu",
                "status": "handed_over",
                "reviewer_notes": "Tag marker verified. Item handed over to Samira in Student Commons."
            }
        ]

        created_claims = 0
        for cdata in sample_claims_data:
            item = items_by_title.get(cdata["item_title"])
            claimant = users_by_email.get(cdata["claimant_email"])
            if item and claimant:
                existing_claim = Claim.query.filter_by(
                    item_id=item.id,
                    claimant_id=claimant.id
                ).first()
                if not existing_claim:
                    claim = Claim(
                        item_id=item.id,
                        claimant_id=claimant.id,
                        verification_details=cdata["verification_details"],
                        contact_info=cdata["contact_info"],
                        status=cdata["status"],
                        reviewer_notes=cdata["reviewer_notes"],
                        handover_confirmed_at=datetime.now(timezone.utc) if cdata["status"] == "handed_over" else None
                    )
                    db.session.add(claim)
                    db.session.commit()
                    created_claims += 1

        print(f"  + Seeded {created_claims} sample ownership claims.")
        print(f"Database seeding completed: {len(sample_items)} total sample items are ready.")


if __name__ == "__main__":
    seed_database()
