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

def types(title, rows, end, caption, tags):
    add("types", title[1], {"title": title, "rows": rows, "end": end}, caption, tags)

def reveal(title, before, after, end, caption, tags):
    add("reveal", title[1], {"title": title, "before": before, "after": after, "end": end}, caption, tags)

def demo(title, app, steps, result, caption, tags):
    add("demo", title, {"title": title, "app": app, "steps": steps, "result": result}, caption, tags)

def confess(scenes, caption, tags):
    add("confess", scenes[0][0], {"scenes": scenes}, caption, tags)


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

# ---- 16 Dec 2026 monthly strategy batch (docs/STRATEGY.md): cold open on the pain; universal and trade alternate.
# 10 useful + 2 promo (the last two quiz/makeover entries). All chats and profiles are illustrations.
chat(("Business owners:", "Why did they leave?"), "New customer", [
 ("them", "Never mind. Found someone.", "7:40 PM"), ("note", "One hour earlier", ""),
 ("them", "How much is it?", "6:38 PM"), ("me", "Please call for price.", "6:55 PM")],
 ("Reply with a", "price range."), "They asked a price and got homework. Tip: answer with a range, then ask one question to narrow it. Save this reply for later.", ["#smallbusiness", "#whatsappbusiness"])
quiz(("Salon owners:", "Who gets the booking?"),
 {"name": "Salon A", "pts": [("DM for price", False), ("No service list", False), ("Last photo from June", False)]},
 {"name": "Salon B", "pts": [("Haircut from Rs 300", True), ("Full service list", True), ("This week's work", True)]},
 "b", ("Put a starting price", "on your page today."), "Two salons, one client. Which would you book? Add a starting price to your top three services today.", ["#salonowner", "#beautymarketing"])
makeover(("Business owners:", "Paying for leads?"), "Before you pay", [
 ("Sharing", "Who else gets it?"), ("Real cost", "Cost per customer"), ("Auto-debit", "How do I stop it?"), ("Trial", "One month first")],
 ("Ask all four", "before you pay."), "Before you pay any app or portal for leads, get these four answers in writing. Save this for the next sales call.", ["#leadgeneration", "#smallbusiness"])
chat(("Clinic owners:", "Lost at the door"), "Patient", [
 ("them", "Couldn't find you. Going back.", "10:52 AM"), ("note", "20 minutes earlier", ""),
 ("them", "I'm outside. Which floor?", "10:32 AM"), ("note", "No reply", "")],
 ("Add your floor", "to Google Maps."), "The patient reached your building and still left. Add the floor and a landmark to your Google address, and pin a photo of the entrance. Share this with a clinic owner.", ["#clinicmarketing", "#googlebusinessprofile"])
quiz(("Business owners:", "Which reply wins?"),
 {"name": "Reply A", "pts": [("Please call us", False), ("No price", False), ("No photo", False)]},
 {"name": "Reply B", "pts": [("A price range", True), ("One real photo", True), ("Today or Sunday?", True)]},
 "b", ("Price, photo, then", "one easy question."), "Same enquiry, two replies. Which one would you answer? Save reply B as a quick reply in WhatsApp Business.", ["#whatsappbusiness", "#sales"])
makeover(("Phone repair shops:", "Are you even open?"), "Your Repair Shop", [
 ("Timings", "10 AM to 9 PM"), ("Holidays", "New Year hours set"), ("Phone", "A number that rings"), ("Photo", "Your shopfront")],
 ("Set holiday hours", "on Google today."), "A customer with a broken phone will not travel to find a shutter down. Set your New Year and Sankranti hours on Google today. Share this with a shop owner.", ["#mobilerepair", "#localseo"])
chat(("Business owners:", "One message short"), "New customer", [
 ("them", "Sorry, we already bought.", "Friday"), ("note", "Four days earlier", ""),
 ("them", "I'll think and tell you.", "Monday"), ("note", "No follow-up was sent", "")],
 ("Follow up once,", "on day two."), "Let me think is not a no. Send one polite message two days later: any question I can answer? Comment if this has happened to you.", ["#smallbusiness", "#sales"])
quiz(("Restaurant owners:", "Who gets the table?"),
 {"name": "Place A", "pts": [("No menu online", False), ("No prices", False), ("Phone not answered", False)]},
 {"name": "Place B", "pts": [("Menu on Google", True), ("Prices shown", True), ("Books on WhatsApp", True)]},
 "b", ("Put your menu and", "prices on Google."), "A family of six is choosing dinner from the sofa. Which place do they pick? Upload your menu to your Google profile today.", ["#restaurantowner", "#restaurantmarketing"])
makeover(("Business owners:", "No new reviews?"), "Your review message", [
 ("When", "Right after the job"), ("Start", "Thank them by name"), ("Link", "Your review link"), ("Ask", "One line, no push")],
 ("Send it to one", "customer today."), "Most owners never ask. Here is a four-part message that asks for a Google review without feeling awkward. Save this and send it today.", ["#googlereviews", "#reputation"])
chat(("Coaching centres:", "Seat lost"), "Parent", [
 ("them", "We paid fees elsewhere.", "Saturday"), ("note", "Two days earlier", ""),
 ("them", "Can we see a demo class?", "Thursday"), ("me", "Will let you know.", "Thursday")],
 ("Offer a date", "in your first reply."), "The parent was ready to visit. When someone asks for a demo, reply with two dates to pick from. Share this with a coaching owner.", ["#coachingcentre", "#educationmarketing"])
quiz(("Business owners:", "Who would you trust?"),
 {"name": "Business A", "pts": [("Only an Instagram page", False), ("No address", False), ("Work buried in posts", False)]},
 {"name": "Business B", "pts": [("A simple website", True), ("Address and number", True), ("Work on one page", True)]},
 "b", ("One clear page", "earns the first call."), "Customers check you before they call. We build simple websites for local businesses in Bangalore and across India.", ["#websitedesign", "#bangalorebusiness"])
makeover(("Local services:", "Losing enquiries?"), "10-minute check", [
 ("Search", "Do you show up?"), ("Call", "Does it connect?"), ("Reply", "How fast is it?"), ("Reviews", "How old is the last?")],
 ("Message us AUDIT", "for a free check."), "Try these four checks on your own business tonight. If you want us to run them for you, message the word AUDIT. It's free.", ["#homeservices", "#bangalorebusiness"])

tips(("Garage owners:", "No bill fights"), [["Send a photo", "of the fault"], ["Get a yes", "on the price"], ["Message when", "the car is ready"]],
 "Most bill arguments start before the bill. Before you open up a car, WhatsApp the owner a photo of the fault and the price, and wait for a yes. Save this for your next job card.", ["#cargarage", "#autorepair"])


# ---- 20 Dec 2026 (audit rules): POV chat, owner moment, 3 messages, no title card
chat(("Cake shop owners:", "Photos, not links"), "New customer", [
 ("them", "Cake photos please?", "9:15 PM"), ("me", "See our Instagram page.", "9:40 PM"),
 ("them", "Never mind. Bye.", "9:44 PM")],
 ("Send photos in", "the chat."), "She asked for photos and got a link. Send 3 cake photos with prices right in the chat. Which do you send first, photos or prices?", ["#bakerybusiness", "#whatsappbusiness", "#shopowner", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#bakerybusiness", "#whatsappbusiness", "#shopowner", "#smallbusinessindia"]  # audit rule 7: 3 to 5 specific tags, never #artellidigital


# ---- 20 Dec 2026: ideas for the four new layouts (audit rules: first-frame scene, 10 to 15 s, question ending, no sales line)
types(("Shop owners:", "3 types on WhatsApp"), [
 ("The Ghost", "Replies days later"), ("The Essay", "One huge paragraph"), ("The Quick One", "Price and photo")],
 ("Which type", "are you?"), "3 types of shop owners on WhatsApp. Type 3 gets the order. Which type are you? Send this to a type 1 friend.", ["#shopowner", "#whatsappbusiness", "#businessowner", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#shopowner", "#whatsappbusiness", "#businessowner", "#smallbusinessindia"]
reveal(("Gym owners:", "Same gym, two pages"),
 {"label": "Page A", "items": ["Timings hidden", "Phone number buried"]},
 {"label": "Page B", "items": ["Timings on top", "Tap to call"]},
 ("Timings and phone", "go first."), "Same gym, two pages. A visitor decides in seconds. Which page would you call? Send this to a gym owner.", ["#gymowner", "#fitnessbusiness", "#smallbusinessindia", "#localbusiness"])
ideas[-1]["tags"] = ["#gymowner", "#fitnessbusiness", "#smallbusinessindia", "#localbusiness"]
demo("Customers message at night?", "WhatsApp Business", ["Open Business tools", "Tap Away message", "Switch it on"],
 ("Late enquiries", "get a reply."), "Late-night enquiries need a quick reply. In WhatsApp Business, open Business tools, then Away message and switch it on. What time do most of your enquiries come in?", ["#whatsappbusiness", "#shopowner", "#smallbusinessindia", "#customerservice"])
ideas[-1]["tags"] = ["#whatsappbusiness", "#shopowner", "#smallbusinessindia", "#customerservice"]
confess([["I'll post on Instagram", "from tomorrow."], ["Said every Sunday", "since March."], ["Post one photo", "today. Just one."]],
 "Every owner has said it. Post one photo of today's work, today. How many Sundays has this been you? Send this to an owner who says tomorrow.", ["#instagramtips", "#shopowner", "#businessowner", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#instagramtips", "#shopowner", "#businessowner", "#smallbusinessindia"]

demo("Shops closing for Christmas?", "Google Business Profile", ["Open your profile", "Tap Edit hours", "Add holiday hours"],
 ("Customers see it", "before they visit."), "Nobody likes a shop visit that ends at a shut door. Add your holiday hours on your Google Business Profile today. Which day are you closed this week?", ["#googlebusinessprofile", "#shopowner", "#localbusiness", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#googlebusinessprofile", "#shopowner", "#localbusiness", "#smallbusinessindia"]

types(("Salon owners:", "3 types of booking"), [
 ("The Notebook", "Bookings on paper"), ("The Memory", "I will remember"), ("The Slot List", "Times in WhatsApp")],
 ("Which type", "are you?"), "3 types of salon owners taking bookings. Type 3 sees every free slot. Which type are you? Send this to a salon owner who says I will remember.", ["#salonowner", "#beautysalon", "#whatsappbusiness", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#salonowner", "#beautysalon", "#whatsappbusiness", "#smallbusinessindia"]

reveal(("Tuition owners:", "Same fee question, two replies"),
 {"label": "Reply A", "items": ["Fees: call us", "No batch timings"]},
 {"label": "Reply B", "items": ["Fees and timings", "Demo class slot"]},
 ("Answer the fee", "question fully."), "A parent asks about fees. Two replies, two outcomes. Which reply would you trust? Send this to a tuition teacher who says call us for fees.", ["#tuitionclasses", "#whatsappbusiness", "#smallbusinessindia", "#localbusiness"])
ideas[-1]["tags"] = ["#tuitionclasses", "#whatsappbusiness", "#smallbusinessindia", "#localbusiness"]

confess([["Boutique owners:", "Same price, typed 20 times?"], ["Save it once as", "a quick reply."], ["Next time, type", "/price. Done."]],
 "Typing the same price again and again? Save it as a WhatsApp Business quick reply, then type / to send it. How many times did you type your price today? Send this to a boutique owner.", ["#whatsappbusiness", "#boutiqueowner", "#shopowner", "#smallbusinessindia"])
ideas[-1]["tags"] = ["#whatsappbusiness", "#boutiqueowner", "#shopowner", "#smallbusinessindia"]

# Rotate formats so two days in a row never look alike: vs, tips, search, myths.
# Ids stay the same; only the order that make_reel.py --next follows changes.
ROTATION = ["chat", "quiz", "makeover", "vs", "tips", "search", "myths", "types", "reveal", "demo", "confess"]
queues = {t: [x for x in ideas if x["template"] == t and x["id"] >= 6] for t in ROTATION}
ordered = [x for x in ideas if x["id"] < 6]
while any(queues.values()):
    for t in ROTATION:
        if queues[t]:
            ordered.append(queues[t].pop(0))
# Queue order for Dec 2026 / Jan 2027: nine older ideas alternating universal and trade finish the audience test
# (21 to 29 Dec), then the 16 Dec strategy batch (41 to 52), then the rest of the backlog.
FRONT = [13, 37, 14, 19, 15, 38, 16, 39, 17] + list(range(41, 53))
by_id = {x["id"]: x for x in ordered}
ordered = [x for x in ordered if x["id"] < 6] + [by_id[i] for i in FRONT] + [x for x in ordered if x["id"] >= 6 and x["id"] not in FRONT]
ideas = ordered

json.dump(ideas, open(os.path.join(ROOT, "calendar.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(ideas), "ideas, ids", min(x["id"] for x in ideas), "to", max(x["id"] for x in ideas))
