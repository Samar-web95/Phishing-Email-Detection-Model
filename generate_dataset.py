import csv
import random

# Seed for reproducibility
random.seed(42)

# Define suspicious TLDs and domains for phishing
phishing_senders = [
    "security-alert@{service}-support.xyz",
    "accounts-update@{service}-verify.com",
    "no-reply@{service}-security-login.net",
    "billing-service@{service}-invoice-info.org",
    "admin@{service}-sys-update.biz",
    "info@secure-{service}-login.info",
    "alert@{service}-billing-info.cc",
    "customer-support@{service}-helpdesk.com",
    "system-update@local-admin-portal.info",
    "hr-benefits@internal-rewards-access.xyz",
]

services = ["paypal", "amazon", "netflix", "chase", "bankofamerica", "google", "microsoft", "apple", "facebook"]

legit_senders = [
    "alerts@{service}.com",
    "no-reply@{service}.com",
    "support@{service}.com",
    "billing@{service}.com",
    "newsletter@techcrunch.com",
    "updates@github.com",
    "notifications@slack.com",
    "info@medium.com",
    "john.doe@company.com",
    "sarah.smith@company.com",
    "hr@company.com",
    "mom@gmail.com",
    "friend@yahoo.com",
]

# Urgency words for phishing
urgency_phrases = [
    "URGENT: Your account has been suspended",
    "Immediate action required: Verify your details",
    "Security Alert: Unauthorized login attempt detected",
    "Billing Failure: Please update your payment method immediately",
    "Your password will expire in 24 hours",
    "Alert: Suspicious activity on your credit card",
    "Action Required: Confirm your personal information",
    "Notice: Account termination pending",
]

# standard subject lines for legit
legit_subjects = [
    "Weekly Project Status Update",
    "Invitation: Lunch tomorrow at 12:30 PM",
    "New comment on your pull request #402",
    "Your Amazon order #402-9382103 has been shipped",
    "Receipt for your subscription renewal",
    "Notes from today's sprint planning meeting",
    "Hey! Checking in on how you're doing",
    "Your weekly digest from Medium",
    "Updated HR policies for 2026",
    "Interview Schedule: Software Engineer Role",
]

phishing_templates = [
    # Template 1: Account Suspension
    {
        "subject": "URGENT: Your {service} account is suspended",
        "body": "Dear customer,\n\nWe detected a series of unauthorized login attempts on your {service} account from an unknown IP address ({ip}). For security reasons, we have temporarily suspended your account.\n\nTo restore full access, you must verify your identity immediately by clicking the secure link below:\n\nhttp://{ip_link}/verify-account/login.html\n\nIf you do not complete verification within 24 hours, your account will be permanently deactivated.\n\nThank you,\n{service} Security Team",
        "sender_choice": phishing_senders,
    },
    # Template 2: Unauthorized Charge / Security Alert
    {
        "subject": "Security Alert: Unauthorized transaction of ${amount} detected",
        "body": "Alert from {service} Fraud Department.\n\nA transaction of ${amount} was processed on your card ending in {digits} at a merchant named 'Electronics Direct' in an unusual location.\n\nIf you did not authorize this charge, please secure your account instantly by visiting our login portal:\n\nhttp://secure-{service}-login-verification-portal.xyz/dispute\n\nFailure to dispute within 48 hours indicates your approval of the charge.\n\nRegards,\n{service} Security Division",
        "sender_choice": phishing_senders,
    },
    # Template 3: Urgent Password Reset
    {
        "subject": "Action Required: Reset your {service} password immediately",
        "body": "Hello User,\n\nOur system detected that your {service} password has been leaked in a recent public database breach. Your account security is at risk.\n\nPlease update your password immediately using our automated tool:\n\nhttp://{service}-password-reset-utility.net/reset-form.php\n\nIf you ignore this email, your login access will be restricted for safety.\n\nBest,\n{service} Accounts Administrator",
        "sender_choice": phishing_senders,
    },
    # Template 4: Fake Invoice
    {
        "subject": "Invoice for Order #{order_id} - Payment Received",
        "body": "Dear Customer,\n\nThank you for your order with {service}. This email confirms that we have successfully charged ${amount} to your default payment method.\n\nYour order details are attached below.\nIf you did not make this purchase, please cancel it immediately to receive a full refund:\n\nhttp://cancel-orders-{service}.cc/cancel?id={order_id}\n\nDo not reply to this email, as this address is unmonitored.\n\nSincerely,\n{service} Billing Dept",
        "sender_choice": phishing_senders,
    },
    # Template 5: System Administrator Quota Full
    {
        "subject": "System Warning: Your mailbox is 99% full",
        "body": "ADMINISTRATIVE NOTICE:\n\nYour email storage space has reached 99.8% of your allowed capacity. You will not be able to send or receive emails in the next 12 hours unless you upgrade your storage space.\n\nTo upgrade to 10GB for free, click the administrative update link below:\n\nhttp://192.168.0.54/admin/mailbox/quota-expand\n\nPlease verify your login credentials when prompted.\n\nHelpdesk Administrator\nOffice IT Infrastructure",
        "sender_choice": ["admin@{service}-sys-update.biz", "system-update@local-admin-portal.info"],
    },
    # Template 6: Lottery / Prize Claim
    {
        "subject": "Congratulations! You have won ${amount} in our promotional draw",
        "body": "Dear Winner,\n\nYou have been selected as the grand prize winner of ${amount} in our annual digital promotion!\n\nTo claim your prize funds, please contact our distribution officer with your personal details and bank routing info by clicking the link:\n\nhttp://claim-rewards-online.xyz/payout\n\nKeep this reference number confidential: PR-{order_id}.\n\nWarm regards,\nPromotions Committee Manager",
        "sender_choice": ["info@secure-{service}-login.info", "hr-benefits@internal-rewards-access.xyz"],
    },
    # Template 7: Tax Refund Scam
    {
        "subject": "IRS Notice: Tax refund of ${amount} is pending approval",
        "body": "Dear Taxpayer,\n\nAfter reviewing your fiscal activities for the year, we have calculated a tax refund of ${amount} is owed to you.\n\nTo process this payout, you must verify your tax profile and submit your credit card details using our secure portal:\n\nhttp://irs-refund-claims-portal.info/tax-portal\n\nDo not reply to this automated system message.\n\nFederal Tax Authority Support",
        "sender_choice": ["alert@{service}-billing-info.cc", "info@secure-{service}-login.info"],
    }
]

legit_templates = [
    # Template 1: Business Meeting / Discussion
    {
        "subject": "Update on the {topic} project deliverables",
        "body": "Hi {name},\n\nI wanted to share a quick update on the {topic} deliverables. The development team has completed the first phase, and we've deployed it to the staging environment. \n\nLet's catch up tomorrow morning to review the feedback from the QA team and plan our next sprint. I've sent a calendar invite. Let me know if that time works.\n\nBest,\n{sender_name}",
        "sender_choice": ["john.doe@company.com", "sarah.smith@company.com"],
    },
    # Template 2: Meeting Invitation
    {
        "subject": "Invitation: {topic} review meeting",
        "body": "You are invited to join the upcoming meeting: {topic} Review.\n\nWhen: Wednesday, June 17, 2026, at 2:00 PM\nWhere: Google Meet / Conference Room B\n\nAgenda:\n1. Recap of milestone objectives.\n2. Review of architecture draft.\n3. Open QA and next steps.\n\nPlease RSVP when you can.\n\nSent via Calendar Updates.",
        "sender_choice": ["notifications@slack.com", "no-reply@{service}.com"],
    },
    # Template 3: Shipping / Order confirmation (safe version, no links asking for login)
    {
        "subject": "Your {service} order #{order_id} has been dispatched",
        "body": "Hi there,\n\nWe are pleased to inform you that your order #{order_id} has been shipped. \n\nEstimated delivery date: {delivery_date}.\nCarrier tracking ID: TRK-{order_id}.\n\nYou can view the full status of your package at any time in your official {service} account under 'Your Orders'. Thank you for shopping with us!\n\nCustomer Support Team,\n{service}",
        "sender_choice": ["alerts@{service}.com", "no-reply@{service}.com"],
    },
    # Template 4: Newsletter / Tech Digest
    {
        "subject": "Weekly Tech Digest: What's new in Python {version}",
        "body": "Hello reader,\n\nHere is your weekly selection of articles from our technology community:\n\n1. What's new in Python {version}: Dynamic feature additions and speed improvements.\n2. Best practices in designing responsive UI with Vanilla CSS.\n3. An introduction to clustering algorithms in Scikit-learn.\n\nRead more at our official blog or unsubscribe in your account settings.\n\nRegards,\nThe Editorial Team",
        "sender_choice": ["newsletter@techcrunch.com", "info@medium.com"],
    },
    # Template 5: GitHub PR Review
    {
        "subject": "[GitHub] Pull Request #402: Added {topic} feature",
        "body": "GitHub Notification:\n\nUser {name} has requested your review on Pull Request #402: 'feat: added {topic} interface integration'.\n\nChanges requested:\n- Refactor vectorizer load sequence in test suite.\n- Verify error handling in dataset loader.\n\nTo view this PR, visit github.com/user/project/pull/402. Reply to this email to add a comment directly.",
        "sender_choice": ["updates@github.com"],
    },
    # Template 6: Personal Check-In
    {
        "subject": "Are we still on for dinner on {day}?",
        "body": "Hey there!\n\nJust checking if you are still free to meet up for dinner on {day} at that new Italian restaurant we talked about. \n\nLet me know if 7:00 PM works for you, or if we need to adjust the time. Talk to you soon!\n\nLove,\n{sender_name}",
        "sender_choice": ["mom@gmail.com", "friend@yahoo.com"],
    },
    # Template 7: HR Notification
    {
        "subject": "Important: HR update on {topic} policies",
        "body": "Hello Employees,\n\nPlease note that the new guidelines regarding {topic} have been finalized and are now effective starting next month. All documents are available on the internal company intranet portal. \n\nIf you have any questions or require adjustments, please consult the HR department on the third floor or contact your direct team manager.\n\nHuman Resources Dept\nCompany Group Inc.",
        "sender_choice": ["hr@company.com"],
    }
]

# Random lists to fill templates
ips = ["192.168.1.1", "10.0.0.12", "185.220.101.4", "45.227.254.3", "198.51.100.42", "203.0.113.195"]
topics = ["phishing-detection", "database-migration", "marketing-campaign", "performance-optimization", "frontend-redesign", "benefits-enrollment", "remote-work"]
names = ["Alice", "Bob", "Charlie", "David", "Emily", "Frank", "Grace", "Henry", "Jack", "Kate"]
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def generate_sample(is_phishing):
    if is_phishing:
        template = random.choice(phishing_templates)
        service = random.choice(services)
        sender = template["sender_choice"][0].format(service=service) if len(template["sender_choice"]) == 1 else random.choice(template["sender_choice"]).format(service=service)
        
        # Populate template parameters
        ip = random.choice(ips)
        ip_link = random.choice([ip, f"login-{service}-secure-verification.xyz", f"update-my-{service}-billing.net"])
        amount = f"{random.randint(10, 5000)}.{random.randint(10, 99)}"
        digits = f"{random.randint(1000, 9999)}"
        order_id = f"{random.randint(100000, 999999)}"
        
        subject = template["subject"].format(service=service.capitalize(), amount=amount, digits=digits, order_id=order_id)
        body = template["body"].format(
            service=service.capitalize(),
            ip=ip,
            ip_link=ip_link,
            amount=amount,
            digits=digits,
            order_id=order_id
        )
        return {
            "sender": sender,
            "subject": subject,
            "body": body,
            "label": 1  # Phishing
        }
    else:
        template = random.choice(legit_templates)
        service = random.choice(services)
        sender = template["sender_choice"][0].format(service=service) if len(template["sender_choice"]) == 1 else random.choice(template["sender_choice"]).format(service=service)
        
        topic = random.choice(topics)
        name = random.choice(names)
        sender_name = random.choice(names)
        order_id = f"{random.randint(100, 999)}-{random.randint(1000000, 9999999)}"
        delivery_date = f"{random.choice(days)}, June {random.randint(18, 25)}"
        version = f"{random.choice(['3.10', '3.11', '3.12', '3.13'])}"
        day = random.choice(days)
        
        subject = template["subject"].format(topic=topic, service=service.capitalize(), order_id=order_id, version=version)
        body = template["body"].format(
            name=name,
            topic=topic,
            sender_name=sender_name,
            service=service.capitalize(),
            order_id=order_id,
            delivery_date=delivery_date,
            version=version,
            day=day
        )
        return {
            "sender": sender,
            "subject": subject,
            "body": body,
            "label": 0  # Safe
        }

def main():
    dataset = []
    
    # Generate 150 phishing and 150 legitimate emails for a balanced dataset of 300 samples
    for _ in range(150):
        dataset.append(generate_sample(is_phishing=True))
    for _ in range(150):
        dataset.append(generate_sample(is_phishing=False))
        
    # Shuffle dataset
    random.shuffle(dataset)
    
    # Save to CSV
    output_file = "emails_dataset.csv"
    with open(output_file, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["sender", "subject", "body", "label"])
        writer.writeheader()
        for sample in dataset:
            writer.writerow(sample)
            
    print(f"Dataset generated successfully with {len(dataset)} samples saved to '{output_file}'.")

if __name__ == "__main__":
    main()
