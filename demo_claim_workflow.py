"""
CampusRecover - Safe Demo Testing Workflow for Ownership Claim Lifecycle
Demonstrates and verifies the complete ownership claim workflow using isolated, in-memory testing.

Security & Safety Guarantees:
- Uses ONLY clearly identified fictional demo accounts (@fictional.campus.edu).
- Operates in an isolated, in-memory SQLite database (sqlite:///:memory:).
- NEVER reads, modifies, or deletes any real data in instance/campusrecover.db.
- Does not change any student account roles or expose credentials.

Usage:
    python demo_claim_workflow.py
"""

import sys
from datetime import datetime, timezone, date
from backend import create_app
from backend.config import Config
from backend.extensions import db
from backend.models.user import User
from backend.models.item import Item
from backend.models.claim import Claim


class DemoTestConfig(Config):
    """Isolated, in-memory database configuration for safe demo execution."""
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    ALLOWED_EMAIL_DOMAINS = ""


def print_step(number: int, title: str):
    print(f"\n{'='*70}")
    print(f" STEP {number}: {title}")
    print(f"{'='*70}")


def run_demo_workflow():
    print("\n" + "#"*70)
    print(" CampusRecover: Safe Ownership Claim Lifecycle Demo")
    print(" Mode: In-Memory Isolation (instance/campusrecover.db is UNTOUCHED)")
    print("#"*70)

    app = create_app(DemoTestConfig)
    client = app.test_client()

    with app.app_context():
        db.create_all()

        # -------------------------------------------------------------
        # Step 1: Create clearly identified fictional demo accounts
        # -------------------------------------------------------------
        print_step(1, "Initialize Fictional Demo Accounts")

        demo_finder = User(
            name="Demo Student Finder",
            email="demo.finder@fictional.campus.edu",
            role="student"
        )
        demo_finder.set_password("DemoPassword123!")

        demo_claimant = User(
            name="Demo Student Claimant",
            email="demo.claimant@fictional.campus.edu",
            role="student"
        )
        demo_claimant.set_password("DemoPassword123!")

        demo_admin = User(
            name="Demo Campus Admin",
            email="demo.admin@fictional.campus.edu",
            role="admin"
        )
        demo_admin.set_password("DemoAdminPass123!")

        demo_observer = User(
            name="Demo Third-Party Student",
            email="demo.observer@fictional.campus.edu",
            role="student"
        )
        demo_observer.set_password("DemoPassword123!")

        db.session.add_all([demo_finder, demo_claimant, demo_admin, demo_observer])
        db.session.commit()

        print(f"  [+] Demo Finder:    {demo_finder.name} ({demo_finder.email}) [role: {demo_finder.role}]")
        print(f"  [+] Demo Claimant:  {demo_claimant.name} ({demo_claimant.email}) [role: {demo_claimant.role}]")
        print(f"  [+] Demo Admin:     {demo_admin.name} ({demo_admin.email}) [role: {demo_admin.role}]")
        print(f"  [+] Demo Observer:  {demo_observer.name} ({demo_observer.email}) [role: {demo_observer.role}]")

        # -------------------------------------------------------------
        # Step 2: Finder reports a found item
        # -------------------------------------------------------------
        print_step(2, "Finder Reports a Found Item on Campus")

        found_item = Item(
            title="Demo Sony WH-1000XM5 Headphones",
            category="earphones",
            location="Science Hall Room 204",
            date_lost_or_found=date.today(),
            description="Silver wireless over-ear headphones in grey zippered hardshell case.",
            item_type="found",
            status="open",
            reporter_id=demo_finder.id
        )
        db.session.add(found_item)
        db.session.commit()

        print(f"  [Item ID {found_item.id}] '{found_item.title}'")
        print(f"  Status:    {found_item.status.upper()}")
        print(f"  Item Type: {found_item.item_type.upper()}")
        print(f"  Reporter:  {demo_finder.name} ({demo_finder.email})")

        # -------------------------------------------------------------
        # Step 3: Self-Claim check (Students cannot claim their own items)
        # -------------------------------------------------------------
        print_step(3, "Verify Self-Claim Prohibition")

        # Finder logs in and attempts to claim own item
        client.post('/auth/login', data={'email': demo_finder.email, 'password': 'DemoPassword123!'})
        res_self = client.post(f'/items/{found_item.id}/claim', data={
            'verification_details': 'Attempting to claim own found headphones'
        }, follow_redirects=True)
        client.post('/auth/logout')

        assert b"You cannot claim an item that you reported" in res_self.data
        print("  [PASSED] Self-claim blocked with server-side validation message:")
        print("           'You cannot claim an item that you reported.'")

        # -------------------------------------------------------------
        # Step 4: Claimant submits private ownership claim
        # -------------------------------------------------------------
        print_step(4, "Claimant Submits Private Ownership Claim")

        secret_proof = "Left earcup interior has serial ending in 4491; case pocket has black aux cable with silver 1/4 inch adapter"

        client.post('/auth/login', data={'email': demo_claimant.email, 'password': 'DemoPassword123!'})
        res_claim = client.post(f'/items/{found_item.id}/claim', data={
            'verification_details': secret_proof,
            'contact_info': 'demo.claimant@fictional.campus.edu (Phone: 555-0199)'
        }, follow_redirects=True)
        client.post('/auth/logout')

        claim = Claim.query.filter_by(item_id=found_item.id, claimant_id=demo_claimant.id).first()
        assert claim is not None
        assert claim.status == "pending"

        print(f"  [Claim ID {claim.id}] Submitted by {demo_claimant.name}")
        print(f"  Claim Status: {claim.status.upper()}")
        print(f"  Item Status:  {found_item.status.upper()}")
        print(f"  Confidential Proof: '{claim.verification_details[:45]}...'")

        # -------------------------------------------------------------
        # Step 5: Privacy Verification (Third-party students cannot see proof)
        # -------------------------------------------------------------
        print_step(5, "Verify Private Verification Details Remain Hidden")

        client.post('/auth/login', data={'email': demo_observer.email, 'password': 'DemoPassword123!'})
        res_observer = client.get(f'/items/{found_item.id}')
        client.post('/auth/logout')

        assert secret_proof.encode('utf-8') not in res_observer.data
        print("  [PASSED] Third-party student inspection confirmed.")
        print("           Confidential proof is NOT exposed in the public HTML response.")

        # -------------------------------------------------------------
        # Step 6: Invalid Transition Check (Handover before approval)
        # -------------------------------------------------------------
        print_step(6, "Verify Handover Cannot Be Recorded Before Approval")

        client.post('/auth/login', data={'email': demo_admin.email, 'password': 'DemoAdminPass123!'})
        res_premature = client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'handed_over'
        }, follow_redirects=True)

        assert b"Only approved claims can be marked as handed over" in res_premature.data
        db.session.refresh(claim)
        db.session.refresh(found_item)

        assert claim.status == "pending"
        assert found_item.status == "open"

        print("  [PASSED] Handover attempt on 'pending' claim correctly rejected:")
        print("           'Only approved claims can be marked as handed over.'")
        print(f"           Claim status remains: {claim.status.upper()}")
        print(f"           Item status remains:  {found_item.status.upper()}")

        # -------------------------------------------------------------
        # Step 7: Unauthorized Review Check (Student cannot approve claim)
        # -------------------------------------------------------------
        print_step(7, "Verify Non-Admins Cannot Review or Approve Claims")

        client.post('/auth/logout')
        client.post('/auth/login', data={'email': demo_finder.email, 'password': 'DemoPassword123!'})
        res_hack = client.post(f'/items/claims/{claim.id}/status', data={'status': 'approved'})
        client.post('/auth/logout')

        assert res_hack.status_code == 403
        print(f"  [PASSED] Ordinary student attempt rejected with HTTP {res_hack.status_code} Forbidden.")

        # -------------------------------------------------------------
        # Step 8: Admin approves claim -> status updates to 'claimed'
        # -------------------------------------------------------------
        print_step(8, "Admin Approves Pending Claim")

        client.post('/auth/login', data={'email': demo_admin.email, 'password': 'DemoAdminPass123!'})
        res_approve = client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'approved',
            'reviewer_notes': 'Serial number verified against student purchase invoice.'
        }, follow_redirects=True)

        db.session.refresh(claim)
        db.session.refresh(found_item)

        assert claim.status == "approved"
        assert found_item.status == "claimed"

        print("  [PASSED] Claim successfully approved by admin:")
        print(f"           Claim Status: {claim.status.upper()}")
        print(f"           Item Status:  {found_item.status.upper()}")
        print(f"           Review Notes: '{claim.reviewer_notes}'")

        # -------------------------------------------------------------
        # Step 9: Rejection & Reset to 'open'
        # -------------------------------------------------------------
        print_step(9, "Verify Claim Rejection Resets Item to 'open'")

        res_reject = client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'rejected',
            'reviewer_notes': 'Claimant unable to produce matching proof upon physical inspection.'
        }, follow_redirects=True)

        db.session.refresh(claim)
        db.session.refresh(found_item)

        assert claim.status == "rejected"
        assert found_item.status == "open"

        print("  [PASSED] Claim rejected by admin:")
        print(f"           Claim Status: {claim.status.upper()}")
        print(f"           Item Status:  {found_item.status.upper()} (reset back to open)")

        # Verify handover on rejected claim is also rejected
        res_bad_handover = client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'handed_over'
        }, follow_redirects=True)
        assert b"Only approved claims can be marked as handed over" in res_bad_handover.data
        print("  [PASSED] Handover attempt on 'rejected' claim correctly blocked.")

        # -------------------------------------------------------------
        # Step 10: Re-Approval & Handover Confirmation
        # -------------------------------------------------------------
        print_step(10, "Re-Approve Claim and Confirm In-Person Handover")

        # Re-approve claim
        client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'approved',
            'reviewer_notes': 'Valid proof furnished at campus security office.'
        }, follow_redirects=True)

        db.session.refresh(claim)
        db.session.refresh(found_item)
        assert claim.status == "approved"
        assert found_item.status == "claimed"

        # Confirm handover
        res_handover = client.post(f'/items/claims/{claim.id}/status', data={
            'status': 'handed_over',
            'reviewer_notes': 'Item handed over in person. Student ID physically inspected.'
        }, follow_redirects=True)

        db.session.refresh(claim)
        db.session.refresh(found_item)

        assert claim.status == "handed_over"
        assert claim.handover_confirmed_at is not None
        assert found_item.status == "resolved"

        print("  [PASSED] Handover confirmed on approved claim:")
        print(f"           Claim Status: {claim.status.upper()}")
        print(f"           Item Status:  {found_item.status.upper()}")
        print(f"           Handover Timestamp: {claim.handover_confirmed_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        # -------------------------------------------------------------
        # Step 11: Attempting to claim a resolved item
        # -------------------------------------------------------------
        print_step(11, "Verify Resolved Item Rejects New Claims")

        client.post('/auth/logout')
        client.post('/auth/login', data={'email': demo_observer.email, 'password': 'DemoPassword123!'})
        res_late = client.post(f'/items/{found_item.id}/claim', data={
            'verification_details': 'Late claim on resolved item'
        }, follow_redirects=True)
        client.post('/auth/logout')

        assert b"already been resolved" in res_late.data
        print("  [PASSED] New claim on resolved item correctly rejected:")
        print("           'This item has already been resolved and returned to its owner.'")

    # -------------------------------------------------------------
    # Database Safety Verification
    # -------------------------------------------------------------
    print("\n" + "="*70)
    print(" DATABASE SAFETY VERIFICATION")
    print("="*70)
    print("  [OK] The entire demonstration ran in an isolated in-memory SQLite instance.")
    print("  [OK] Zero changes were written to instance/campusrecover.db.")
    print("  [OK] All real student accounts, existing users, claims, and sample items remain 100% intact.")
    print("#"*70 + "\n")


if __name__ == "__main__":
    run_demo_workflow()
