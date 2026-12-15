"""Builds calendar.json (the reel idea list). Edit/extend here, then run: python3 tools/build_calendar.py"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = ["#digitalmarketing", "#artellidigital", "#smallbusinessindia", "#digitalmarketingindia"]
CTA = "Want a free marketing audit for your business? Message us."
ideas = []

def add(template, title, data, caption, tags):
    ideas.append({"id": 4 + len(ideas), "template": template, "title": title, "data": data,
                  "caption": caption if any(k in caption for k in ("Save ", "Share ", "Which", "Comment ")) else caption + " " + CTA,
                  "tags": list(dict.fromkeys(tags + BASE))[:8]})

def myths(title, pairs, caption, tags):
    add("myths", title, {"title": title, "pairs": pairs}, caption, tags)

def vs(title, rows, caption, tags):
    add("vs", title, {"title": "Owner thinks", "sub": "Customer does", "rows": rows}, caption, tags)

def tips(title, items, caption, tags):
    add("tips", title[1], {"title": title, "items": items}, caption, tags)

def search(query, time, caption, tags):
    add("search", "search " + query, {"query": query, "time": time}, caption, tags)

def chat(title, contact, msgs, end, caption, tags):
    add("chat", title[1], {"title": title, "contact": contact, "msgs": msgs, "end": end}, caption, tags)

def quiz(q, a, b, win, answer, caption, tags):
    add("quiz", q[0], {"q": q, "a": a, "b": b, "win": win, "answer": answer}, caption, tags)

def makeover(title, biz, fields, end, caption, tags):
    add("makeover", title[0], {"title": title, "biz": biz, "fields": fields, "end": end}, caption, tags)


myths("Social media myths", [
 ("Posting once a week", "is enough.", "Consistency builds", "trust and reach."),
 ("Only young people", "use Instagram.", "Your customers", "are scrolling it too."),
 ("Followers equal", "customers.", "Enquiries equal", "customers.")],
 "Three social media myths, busted.", ["#socialmediamarketing", "#instagramtips"])
myths("Website myths", [
 ("A Facebook page", "is my website.", "You don't own that page.", "A website is yours."),
 ("My website is live,", "so I'm done.", "Visitors need a", "clear next step."),
 ("Websites are", "too expensive.", "A missed customer", "costs more.")],
 "Three website myths, busted.", ["#websitedesign", "#smallbusiness"])
myths("Ad myths", [
 ("Ads only work", "for big budgets.", "Start small, test,", "scale what works."),
 ("I boosted a post,", "so I ran ads.", "Boosting is not a", "full ad strategy."),
 ("Ads give instant", "sales.", "Ads bring enquiries.", "Follow-up closes them.")],
 "Three ad myths, busted.", ["#metaads", "#googleads"])
myths("Google profile myths", [
 ("My Google listing", "just works.", "It needs photos,", "reviews and updates."),
 ("Reviews don't", "matter.", "People read reviews", "before they call."),
 ("Being listed means", "being found.", "Complete profiles", "get noticed more.")],
 "Three Google Business Profile myths, busted.", ["#googlebusinessprofile", "#localseo"])
myths("Branding myths", [
 ("A logo is", "a brand.", "A brand is how people", "remember you."),
 ("Customers don't", "notice design.", "First impressions", "form fast."),
 ("I'll fix my look", "later.", "Every post is your", "first impression.")],
 "Three branding myths, busted.", ["#branding", "#smallbusinessindia"])
myths("Video myths", [
 ("I need fancy", "equipment.", "A phone and good", "light are enough."),
 ("Videos must be", "long.", "Short and clear", "wins attention."),
 ("I'm not", "camera-ready.", "People trust real", "faces and real work.")],
 "Three video myths, busted.", ["#reels", "#videomarketing"])
myths("Lead myths", [
 ("More likes mean", "more leads.", "Likes are applause.", "Leads are enquiries."),
 ("I'll reply when", "I'm free.", "Fast replies win", "the customer."),
 ("Leads will come", "by themselves.", "A system brings", "them every week.")],
 "Three lead generation myths, busted.", ["#leadgeneration", "#sales"])
myths("Messaging myths", [
 ("Email is", "dead.", "Email still reaches", "people who opted in."),
 ("Spamming gets", "customers.", "Permission builds", "lasting customers."),
 ("One message is", "enough.", "A polite follow-up", "often wins the sale.")],
 "Three messaging myths, busted.", ["#whatsappbusiness", "#emailmarketing"])

vs("Online search", [
 (("We're the best", "in the area."), ("Searches Google,", "finds a rival.")),
 (("Our work speaks", "for itself."), ("Can't see photos", "or reviews.")),
 (("Customers will", "find us."), ("Picks the first", "name they see."))],
 "What owners think and what customers do.", ["#localbusiness", "#customerjourney"])
vs("Instagram", [
 (("Posting is a", "waste of time."), ("Checks your page", "before buying.")),
 (("Our page", "looks fine."), ("Last post was", "months ago.")),
 (("I'll answer DMs", "tomorrow."), ("Already messaged", "your competitor."))],
 "Your Instagram page is your shop window.", ["#instagrammarketing", "#smallbusiness"])
vs("Phone calls", [
 (("Missed call?", "They'll call back."), ("Called the next", "number on the list.")),
 (("No time to", "reply today."), ("Wanted a quote", "right now.")),
 (("Our hours are", "on the board."), ("Looked online,", "found no hours."))],
 "Speed wins customers.", ["#customerservice", "#localbusiness"])
vs("Website", [
 (("Our website", "is fine."), ("Opens slowly,", "goes back.")),
 (("Details are on", "page six."), ("Couldn't find a", "phone number.")),
 (("We'll fix it", "next month."), ("Booked someone", "else today."))],
 "Small website problems cost real enquiries.", ["#websitedesign", "#ux"])
vs("Reviews", [
 (("Reviews don't", "matter much."), ("Reads three reviews", "before calling.")),
 (("Reply to bad", "reviews? No."), ("Notices how you", "handle problems.")),
 (("Ask for reviews?", "Awkward."), ("Happy to leave one", "if asked."))],
 "Reviews decide a lot of choices.", ["#onlinereviews", "#reputation"])
vs("Price", [
 (("Lowest price", "wins."), ("Chooses the one", "they trust.")),
 (("Customers only", "compare price."), ("Compares reviews,", "photos, speed.")),
 (("Discounts bring", "loyal buyers."), ("Loyalty comes from", "good service."))],
 "Price is rarely the only reason people choose you.", ["#pricing", "#businesstips"])

tips(("Shop owners:", "Instagram tips"), [["Show real work,", "not just offers"], ["Reply to every", "comment and DM"], ["Use a clear", "call to action"]],
 "Three simple Instagram tips for shop owners across India.", ["#instagramtips", "#socialmediatips"])
tips(("Clinic owners:", "Google tips"), [["Add real photos", "of your work"], ["Fill in hours", "and services"], ["Ask happy customers", "for reviews"], ["Reply to every", "review"]],
 "Get your Google Business Profile ready.", ["#googlebusinessprofile", "#localseo"])
tips(("Gym owners:", "ad basics"), [["Start small and", "test 2 or 3 ads"], ["Target your", "local area"], ["Track enquiries,", "not just likes"]],
 "Three basics before you spend on ads.", ["#metaads", "#googleads"])
tips(("Salon owners:", "4 reel ideas"), [["Before and after", "of your work"], ["A day in your", "business"], ["Answer one", "customer question"], ["Meet the team", "behind the work"]],
 "Four reel ideas any small business in India can film this week.", ["#reelsideas", "#contentcreation"])
tips(("Coaching centres:", "website basics"), [["Fast loading", "on mobile"], ["A phone number", "at the top"], ["One clear", "call to action"]],
 "Three website basics that help turn visitors into enquiries.", ["#websitedesign", "#smallbusiness"])
tips(("Boutique owners:", "WhatsApp tips"), [["Add a clear", "business profile"], ["Save quick replies", "for common questions"], ["Reply fast,", "even if short"]],
 "Three WhatsApp Business habits that help close sales.", ["#whatsappbusiness", "#customerservice"])
tips(("Restaurant owners:", "get reviews"), [["Ask right after", "a happy moment"], ["Share your direct", "review link"], ["Say thank you", "to every reviewer"]],
 "Three ways to collect more Google reviews.", ["#googlereviews", "#reputation"])
tips(("Busy owners:", "content plan"), [["Plan one week", "in advance"], ["Mix tips, work", "and offers"], ["Post at the", "same time daily"]],
 "A simple content calendar for busy owners.", ["#contentplanning", "#socialmediatips"])

search("best dentist near me", "11 PM.", "Would a new patient find your clinic?", ["#dentist", "#clinicmarketing"])
search("wedding photographer near me", "9 PM.", "Would a couple find your studio?", ["#photographer", "#weddings"])
search("yoga classes near me", "6 AM.", "Would a new student find your studio?", ["#yoga", "#fitnessmarketing"])
search("home tutor near me", "8 PM.", "Would a parent find your classes?", ["#tuition", "#educationmarketing"])
search("best salon near me", "10 PM.", "Would a new client find your salon?", ["#salon", "#beautymarketing"])
search("ac repair near me", "2 PM.", "Would a customer find your service?", ["#homeservices", "#localbusiness"])

# ---- 15 Dec 2026: fresh formats (chat, quiz, makeover); one business type per reel, all-India
chat(("Business owners:", "Late enquiry"), "New customer", [
 ("them", "Any slot free tomorrow?", "11:42 PM"), ("them", "Hello? Are you open?", "11:58 PM"),
 ("note", "No reply for 9 hours", ""), ("me", "Sorry, just saw this!", "8:50 AM"),
 ("them", "Booked elsewhere. Thanks.", "8:52 AM")],
 ("Fix: turn on a", "WhatsApp auto-reply."), "A 9-hour silence lost this booking. Tip: in WhatsApp Business, switch on the away message so every late enquiry gets an instant reply. Save this for later.", ["#smallbusiness", "#whatsappbusiness", "#smallbusinessindia", "#digitalmarketingindia"])
quiz(("Clinic owners:", "Who gets the call?"),
 {"name": "Clinic A", "pts": [("Real photos of the clinic", True), ("Every review answered", True), ("Timings clearly listed", True)]},
 {"name": "Clinic B", "pts": [("No photos at all", False), ("No reviews yet", False), ("Timings missing", False)]},
 "a", ("Add photos, list timings,", "reply to reviews."), "Two clinics, one patient. Which one would you call? Three free fixes on your Google profile make the difference. Share this with a clinic owner.", ["#clinicmarketing", "#googlebusinessprofile", "#smallbusinessindia", "#digitalmarketingindia"])
makeover(("Business owners:", "Google profile"), "Your Business", [
 ("Photos", "12 real photos"), ("Timings", "9 AM to 8 PM"), ("Phone", "One tap to call"), ("Reviews", "Every review answered")],
 ("Fill all 4 fields", "on Google today."), "Is your Google profile complete? Photos, timings, phone and reviews are free to fix today. Save this checklist.", ["#localbusiness", "#googlebusinessprofile", "#smallbusinessindia", "#digitalmarketingindia"])
chat(("Restaurant owners:", "Party orders"), "New customer", [
 ("them", "Do you take party orders?", "4:10 PM"), ("them", "Need 40 plates Saturday.", "4:11 PM"),
 ("me", "Yes! Menu sent just now.", "4:13 PM"), ("them", "Great, booking with you.", "4:20 PM")],
 ("Save your menu as a", "WhatsApp quick reply."), "A 40-plate order was won in minutes. Tip: save your menu and prices as a quick reply in WhatsApp Business. Comment if party orders reach you on WhatsApp.", ["#restaurantowner", "#whatsappbusiness", "#smallbusinessindia", "#digitalmarketingindia"])
quiz(("Business owners:", "Who gets the click?"),
 {"name": "Business A", "pts": [("Old, dark photos", False), ("Last post: 3 months ago", False), ("No prices shown", False)]},
 {"name": "Business B", "pts": [("Fresh, bright photos", True), ("A new post every week", True), ("Prices on the page", True)]},
 "b", ("Post weekly, show prices,", "use bright photos."), "Two businesses, one shopper. Which one would you follow? Save these three Instagram habits.", ["#smallbusiness", "#instagrammarketing", "#smallbusinessindia", "#digitalmarketingindia"])
makeover(("Restaurant owners:", "Instagram page"), "Your Restaurant", [
 ("Bio", "Cuisine and city"), ("Link", "One tap to order"), ("Highlights", "Best dishes saved"), ("Pinned post", "Today's special")],
 ("A clear page", "gets more orders."), "Four small fixes for a restaurant Instagram page.", ["#restaurantmarketing", "#instagramtips"])
chat(("Coaching centres:", "Parent enquiry"), "Parent", [
 ("them", "What are your batch timings?", "6:05 PM"), ("note", "Reply came after 2 days", ""),
 ("me", "Timings are 5 to 8 PM.", "Two days later"), ("them", "We joined another class.", "6:30 PM")],
 ("Put timings where", "parents can see."), "Parents decide fast. Make answers easy to find.", ["#coachingcentre", "#educationmarketing"])
quiz(("Tuition teachers:", "Who gets the call?"),
 {"name": "Teacher A", "pts": [("Phone number hidden", False), ("No results shown", False), ("No parent reviews", False)]},
 {"name": "Teacher B", "pts": [("Number at the top", True), ("Student results shown", True), ("Parent reviews", True)]},
 "b", ("Parents call the teacher", "they can check."), "Two teachers, one parent. Who gets the call?", ["#tuition", "#educationmarketing"])
makeover(("AC repair services:", "Get found"), "Your AC Repair", [
 ("Phone", "Call button on top"), ("Areas", "Cities you serve"), ("Photos", "Real jobs done"), ("Reviews", "Recent and answered")],
 ("A clear profile", "gets more jobs."), "Four small fixes that bring in repair jobs.", ["#homeservices", "#localseo"])

# Rotate formats so two days in a row never look alike: vs, tips, search, myths.
# Ids stay the same; only the order that make_reel.py --next follows changes.
ROTATION = ["chat", "quiz", "makeover", "vs", "tips", "search", "myths"]
queues = {t: [x for x in ideas if x["template"] == t and x["id"] >= 6] for t in ROTATION}
ordered = [x for x in ideas if x["id"] < 6]
while any(queues.values()):
    for t in ROTATION:
        if queues[t]:
            ordered.append(queues[t].pop(0))
ideas = ordered

json.dump(ideas, open(os.path.join(ROOT, "calendar.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(ideas), "ideas, ids", min(x["id"] for x in ideas), "to", max(x["id"] for x in ideas))
