# -*- coding: utf-8 -*-
"""What the radar reads, per edition and impact type.

Mirrors sections 1, 4 and 4a of Sonal's requirement (18 Dec 2026). Each query
is tagged (business, impact) so the writer knows why an item was collected.
Impact types: government, direct, indirect, market.
"""

SHARED_GOV = [
    "e-commerce rules Consumer Affairs amendment",
    "CCPA e-commerce dark patterns",
    "GST Council e-commerce operator",
    "CBIC notification e-commerce",
    "DPIIT e-commerce FDI policy",
    "CCI Amazon Flipkart",
    "country of origin filter e-commerce",
]

EDITIONS = {
    "rk": {
        "brand": "RK Intelligence",
        "scope": "RKW and Robust Kommerce",
        "businesses": ["RKW", "Robust Kommerce"],
        "sections": ["Government and regulators", "Direct competition",
                     "Market changes", "Robust Kommerce"],
        "context": (
            "RKW is Amazon India's first-party (1P) supplier for about 3,000 FMCG and "
            "consumer brands, and the main supplier of stock to Amazon Now, Amazon's "
            "quick-commerce service. Its rivals are the other quick-commerce and grocery "
            "apps (Blinkit, Zepto, Swiggy Instamart, Flipkart Minutes, BigBasket, JioMart) "
            "and any change in how FMCG brands sell to them. Robust Kommerce runs "
            "international fashion brands in India through its own stores and mall "
            "space: Mango, NEXT, Nautica and Women'secret. Its rivals are other "
            "international and premium apparel retailers and franchise operators "
            "(Zara, H&M, Uniqlo, M&S, Westside, Shoppers Stop). "
            "Out of scope: Valuecart news, Cars24, Scapia."),
        "queries": [
            *[(q, "RKW", "government") for q in SHARED_GOV],
            ("FSSAI e-commerce", "RKW", "government"),
            ("FSSAI quick commerce dark store", "RKW", "government"),
            ("gig workers social security aggregators", "RKW", "government"),
            ("labour code platform workers fund", "RKW", "government"),
            ("BIS quality control order", "RKW", "government"),
            ("Amazon Now", "RKW", "direct"),
            ("Amazon India vendors", "RKW", "direct"),
            ("Blinkit", "RKW", "direct"),
            ("Zepto", "RKW", "direct"),
            ("Swiggy Instamart", "RKW", "direct"),
            ("Flipkart Minutes", "RKW", "direct"),
            ("BigBasket", "RKW", "direct"),
            ("JioMart quick commerce", "RKW", "direct"),
            ("quick commerce dark stores", "RKW", "direct"),
            ("Hindustan Unilever", "RKW", "indirect"),
            ("Dabur", "RKW", "indirect"),
            ("Marico", "RKW", "indirect"),
            ("Nestle India", "RKW", "indirect"),
            ("ITC FMCG", "RKW", "indirect"),
            ("P&G India", "RKW", "indirect"),
            ("FMCG brands quick commerce", "RKW", "indirect"),
            ("FMCG demand growth", "RKW", "market"),
            ("FMCG price hike", "RKW", "market"),
            ("NielsenIQ FMCG", "RKW", "market"),
            ("Mango India store", "Robust Kommerce", "direct"),
            ("NEXT India Myntra", "Robust Kommerce", "direct"),
            ("Nautica India", "Robust Kommerce", "direct"),
            ("Women'secret India", "Robust Kommerce", "direct"),
            ("Zara India", "Robust Kommerce", "direct"),
            ("H&M India", "Robust Kommerce", "direct"),
            ("Uniqlo India", "Robust Kommerce", "direct"),
            ("Marks & Spencer India", "Robust Kommerce", "direct"),
            ("Westside Trent stores", "Robust Kommerce", "direct"),
            ("Shoppers Stop", "Robust Kommerce", "direct"),
            ("India UK trade agreement apparel", "Robust Kommerce", "government"),
            ("mall rentals footfall India", "Robust Kommerce", "market"),
        ],
    },
    "wb": {
        "brand": "Westbury Intelligence",
        "scope": "Nike online business",
        "businesses": ["Westbury", "Westbury Kommerce"],
        "sections": ["Government and regulators", "Direct competition and Nike",
                     "Market changes", "Westbury Kommerce"],
        "context": (
            "Westbury is Nike's online seller in India, on six marketplaces: Amazon, "
            "Flipkart, Myntra, Ajio, Nykaa Fashion and Tata CLiQ. It is the seller of "
            "record, so listing, invoice, pricing and product-information rules fall on "
            "it. Its rivals are the other sportswear brands (Adidas, Puma, Skechers, "
            "ASICS, New Balance) and other brand operators such as BrandMan Retail and "
            "Agilitas. Westbury Kommerce covers the partnership with Aditya Birla "
            "Fashion and Retail (ABFRL) only: no other Aditya Birla companies. "
            "Out of scope: Valuecart news, Cars24, Scapia."),
        "queries": [
            *[(q, "Westbury", "government") for q in SHARED_GOV],
            ("BIS footwear quality control order", "Westbury", "government"),
            ("GST rate apparel footwear", "Westbury", "government"),
            ("import duty footwear India", "Westbury", "government"),
            ("Nike India", "Westbury", "direct"),
            ("Nike results", "Westbury", "direct"),
            ("Nike Inc", "Westbury", "direct"),
            ("Adidas India", "Westbury", "direct"),
            ("Puma India", "Westbury", "direct"),
            ("Skechers India", "Westbury", "direct"),
            ("ASICS India", "Westbury", "direct"),
            ("New Balance India", "Westbury", "direct"),
            ("BrandMan Retail", "Westbury", "direct"),
            ("Agilitas Sports", "Westbury", "direct"),
            ("Decathlon India", "Westbury", "direct"),
            ("Amazon seller fee India", "Westbury", "market"),
            ("Flipkart seller penalty", "Westbury", "market"),
            ("Myntra sellers", "Westbury", "market"),
            ("Ajio", "Westbury", "market"),
            ("Nykaa Fashion", "Westbury", "market"),
            ("Tata CLiQ", "Westbury", "market"),
            ("end of season sale fashion India", "Westbury", "market"),
            ("ABFRL", "Westbury Kommerce", "indirect"),
            ("Aditya Birla Fashion", "Westbury Kommerce", "indirect"),
            ("sportswear market India", "Westbury", "market"),
            ("footwear demand India", "Westbury", "market"),
        ],
    },
}

RSS = {
    "PIB": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3",
    "Inc42": "https://inc42.com/feed/",
    "Entrackr": "https://entrackr.com/rss",  # /feed/ 404s since Dec 2026
    "YourStory": "https://yourstory.com/feed",
    "Mint": "https://www.livemint.com/rss/news",
}

# PIB / RSS items are kept only if a keyword appears (section 5, step 2).
RSS_KEYWORDS = [
    "e-commerce", "ecommerce", "marketplace", "quality control", "bis ",
    "gst", "fssai", "footwear", "quick commerce", "dark store", "gig worker",
    "platform worker", "trade agreement", "fmcg", "apparel", "textile",
    "consumer affairs", "ccpa", "amazon", "flipkart", "blinkit", "zepto",
    "instamart", "nike", "myntra", "retail",
]

# Fixed-date rules for "Dates coming up" (step 6). Code computes days left and
# drops a date once it has passed. ADD NEW DATES HERE: the model cannot.
DATES = {
    "rk": [
        ("2027-01-01", "amended e-commerce rules in force"),
        ("2027-07-01", "country-of-origin filter required on marketplaces"),
    ],
    "wb": [
        ("2027-01-01", "amended e-commerce rules in force"),
        ("2027-07-01", "country-of-origin filter required on marketplaces"),
        ("2027-07-31", "footwear BIS relief ends"),
    ],
}
