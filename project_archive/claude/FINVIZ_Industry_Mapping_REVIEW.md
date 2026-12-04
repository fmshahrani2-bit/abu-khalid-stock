# مراجعة جدول مقابلة صناعات TradingView ↔ FINVIZ (FINVIZ Industry Mapping Engine)
> **الحالة: ملغى 2026-12-04 (قرار المستخدم: "طبق اللي يقوله ابو خالد"). لا يُستخدم أي صف.** المصدر الآن FINVIZ نفسه في المتصفح المدمج (External_Drivers_Method §4). يبقى المستند للأرشيف فقط. أُنشئ 2026-12-03 بطلب المستخدم (الحل الأول).
> **المصادر:** صناعات TradingView: 129 صناعة من 5,691 سهماً أمريكياً (NYSE وNASDAQ وAMEX)، جُمعت بسكربت قراءة فقط (GitHub: scripts/tv_industries.py → mapping/tv_industries.json). صناعات FINVIZ: 144 صناعة وقطاع كل منها من صفحات المجموعات المسموحة (groups.ashx) فقط → mapping/finviz_industries.csv. لم تُستخدم Screener ولا صفحات الأسهم (ممنوعة آلياً).
> **أساس الثقة [استنتاج غير مؤكد]:** لا يمكن التحقق آلياً من صناعة كل سهم في FINVIZ لأن صفحات الأسهم ممنوعة. لذلك بُنيت المقابلة على نشاط أكبر شركات كل صناعة في TradingView (عمود الأمثلة)، وعلى معرفتي بتصنيفها في FINVIZ، لا على تشابه الاسم. أي صناعة تتوزع أكبر شركاتها على أكثر من صناعة في FINVIZ صُنّفت تقريبية حتى لو تطابق الاسم (مثل Biotechnology وInformation Technology Services وMarine Shipping).

**التصنيف:** Exact Match = الاسم والنشاط متطابقان (11). High Confidence = الاسم مختلف والنشاط نفسه وأكبر الشركات في صناعة FINVIZ واحدة (56). Approximate Match = تتوزع على أكثر من صناعة في FINVIZ أو تختلف عيّنتها؛ تُعرض المرشحات ولا تُعتمد تلقائياً (56). Unmatched = خليط أو أدوات غير أسهم تشغيلية؛ لا تخمين (6).
**طريقة الموافقة المقترحة:** (1) توافق على Exact وHigh دفعة واحدة أو تستثني ما تريد. (2) لكل صف Approximate: تختار صناعة FINVIZ واحدة من المرشحات، أو ترفضه. (3) Unmatched تبقى خارج النظام. عند الموافقة تتغير حالة الصف في mapping/finviz_tv_map.csv إلى Approved، ولا يقرأ المحرك (scripts/finviz_map.py) غيرها.

## الجدول الكامل (129 صناعة)
| # | TradingView Industry | FINVIZ Industry | Confidence | Mapping Status | عدد الأسهم | ملاحظة / أمثلة |
|---|---|---|---|---|---|---|
| 1 | Aerospace & Defense | Aerospace & Defense | Exact Match | Pending Review | 81 | GE, RTX, LMT, BA/PA |
| 2 | Airlines | Airlines | Exact Match | Pending Review | 19 | DAL, UAL, LUV, AAL |
| 3 | Aluminum | Aluminum | Exact Match | Pending Review | 5 | AA, CENX, CSTM, KALU |
| 4 | Beverages: Non-Alcoholic | Beverages - Non-Alcoholic | Exact Match | Pending Review | 15 | KO, MNST, CCEP, KDP |
| 5 | Engineering & Construction | Engineering & Construction | Exact Match | Pending Review | 64 | PWR, FER, FIX, EME |
| 6 | Internet Retail | Internet Retail | Exact Match | Pending Review | 28 | AMZN, MELI, EBAY, CPNG |
| 7 | Railroads | Railroads | Exact Match | Pending Review | 6 | UNP, CSX, CP, CNI |
| 8 | Restaurants | Restaurants | Exact Match | Pending Review | 48 | MCD, SBUX, CMG, YUM |
| 9 | Semiconductors | Semiconductors | Exact Match | Pending Review | 91 | NVDA, AVGO, MU, AMD |
| 10 | Steel | Steel | Exact Match | Pending Review | 15 | NUE, STLD, RS, CLF |
| 11 | Tobacco | Tobacco | Exact Match | Pending Review | 3 | PM, MO, TPB |
| 12 | Advertising/Marketing Services | Advertising Agencies | High Confidence | Pending Review | 31 | DJT من الأمثلة نشاطه مختلف — OMC, PTRN, DJT, QNST |
| 13 | Apparel/Footwear Retail | Apparel Retail | High Confidence | Pending Review | 29 | TPR سلع فاخرة — TJX, ROST, TPR, BURL |
| 14 | Automotive Aftermarket | Auto Parts | High Confidence | Pending Review | 5 | LKQ, DORM, XPEL, SMP |
| 15 | Building Products | Building Products & Equipment | High Confidence | Pending Review | 24 | WSO توزيع — MAS, CSL, WSO, WSO.B |
| 16 | Cable/Satellite TV | Telecom Services | High Confidence | Pending Review | 8 | CMCSA, SKYD, ECHO, CHTRP |
| 17 | Chemicals: Agricultural | Agricultural Inputs | High Confidence | Pending Review | 16 | NTR, CF, MOS, ICL |
| 18 | Computer Peripherals | Computer Hardware | High Confidence | Pending Review | 20 | ANET/STX/WDC/SNDK — ANET, STX, WDC, SNDK |
| 19 | Construction Materials | Building Materials | High Confidence | Pending Review | 15 | CRH, MLM, VMC, AMRZ |
| 20 | Containers/Packaging | Packaging & Containers | High Confidence | Pending Review | 19 | PKG, SW, AMCR, BALL |
| 21 | Department Stores | Department Stores | High Confidence | Pending Review | 5 | OLLI متجر مخفّض — DDS, OLLI, M, KSS |
| 22 | Discount Stores | Discount Stores | High Confidence | Pending Review | 3 | FIVE قد تكون Specialty Retail — DG, DLTR, FIVE |
| 23 | Electric Utilities | Utilities - Regulated Electric | High Confidence | Pending Review | 71 | NEE, SOJE, SOJD, SO |
| 24 | Electronic Components | Electronic Components | High Confidence | Pending Review | 24 | الاسم مطابق، وNVT قد تكون Electrical Equipment & Parts — APH, GLW, CLS, NVT |
| 25 | Electronics Distributors | Electronics & Computer Distribution | High Confidence | Pending Review | 10 | SNX, ARW, AVT, REZI |
| 26 | Electronics/Appliance Stores | Specialty Retail | High Confidence | Pending Review | 4 | BBY, GME, PLBL, QVCG |
| 27 | Environmental Services | Waste Management | High Confidence | Pending Review | 18 | WM, RSG, WCN, GFL |
| 28 | Financial Publishing/Services | Financial Data & Stock Exchanges | High Confidence | Pending Review | 8 | EFX قد تكون Consulting Services — SPGI, MCO, MSCI, EFX |
| 29 | Food Distributors | Food Distribution | High Confidence | Pending Review | 11 | SYY, USFD, CHEF, UNFI |
| 30 | Food Retail | Grocery Stores | High Confidence | Pending Review | 15 | KR, TBBB, ACI, SFM |
| 31 | Food: Major Diversified | Packaged Foods | High Confidence | Pending Review | 8 | KHC, GIS, CAG, HLF |
| 32 | Home Improvement Chains | Home Improvement Retail | High Confidence | Pending Review | 5 | BLDR مواد بناء — HD, LOW, BLDR, FND |
| 33 | Homebuilding | Residential Construction | High Confidence | Pending Review | 24 | DHI, PHM, LEN.B, LEN |
| 34 | Hospital/Nursing Management | Medical Care Facilities | High Confidence | Pending Review | 12 | HCA, THC, UHS, PACS |
| 35 | Household/Personal Care | Household & Personal Products | High Confidence | Pending Review | 21 | PG, CL, KMB, EL |
| 36 | Industrial Conglomerates | Conglomerates | High Confidence | Pending Review | 3 | MMM, AIIR, ISPR |
| 37 | Industrial Specialties | Specialty Chemicals | High Confidence | Pending Review | 18 | SHW, PPG, RPM, AXTA |
| 38 | Insurance Brokers/Services | Insurance Brokers | High Confidence | Pending Review | 18 | MRSH, AJG, AON, WTW |
| 39 | Integrated Oil | Oil & Gas Integrated | High Confidence | Pending Review | 42 | CNQ قد تكون E&P — XOM, CVX, TTE, CNQ |
| 40 | Investment Banks/Brokers | Capital Markets | High Confidence | Pending Review | 56 | GS/PD, GS/PA, GS/PC, GS |
| 41 | Life/Health Insurance | Insurance - Life | High Confidence | Pending Review | 27 | MFC, PRS, PFH, PRU |
| 42 | Major Banks | Banks - Diversified | High Confidence | Pending Review | 133 | JPM/PJ, JPM/PC, JPM/PD, JPM/PL |
| 43 | Major Telecommunications | Telecom Services | High Confidence | Pending Review | 15 | BCE, LUMN, LBTYB, LBTYA |
| 44 | Managed Health Care | Healthcare Plans | High Confidence | Pending Review | 8 | UNH, ELV, CI, HUM |
| 45 | Medical Distributors | Medical Distribution | High Confidence | Pending Review | 9 | MCK, COR, CAH, HSIC |
| 46 | Motor Vehicles | Auto Manufacturers | High Confidence | Pending Review | 29 | TSLA, RACE, GM, F |
| 47 | Movies/Entertainment | Entertainment | High Confidence | Pending Review | 43 | DIS, LYV, TKO, LLYVK |
| 48 | Office Equipment/Supplies | Business Equipment & Supplies | High Confidence | Pending Review | 4 | HNI, MLKN, ACCO, VIRC |
| 49 | Oil & Gas Pipelines | Oil & Gas Midstream | High Confidence | Pending Review | 30 | ENB, WMB, EPD, KMI |
| 50 | Oil & Gas Production | Oil & Gas E&P | High Confidence | Pending Review | 40 | COP, FANG, RRC, AR |
| 51 | Oil Refining/Marketing | Oil & Gas Refining & Marketing | High Confidence | Pending Review | 11 | MPC, VLO, PSX, DINO |
| 52 | Oilfield Services/Equipment | Oil & Gas Equipment & Services | High Confidence | Pending Review | 32 | HAL, FTI, NOV, SEI |
| 53 | Other Consumer Specialties | Footwear & Accessories | High Confidence | Pending Review | 2 | عينة 2 (ساعات) — FOSL, MOV |
| 54 | Personnel Services | Staffing & Employment Services | High Confidence | Pending Review | 24 | KFY, RHI, MAN, AMN |
| 55 | Pharmaceuticals: Generic | Drug Manufacturers - Specialty & Generic | High Confidence | Pending Review | 1 | سهم واحد — TEVA |
| 56 | Publishing: Books/Magazines | Publishing | High Confidence | Pending Review | 5 | WLYB, WLY, SCHL, VALU |
| 57 | Publishing: Newspapers | Publishing | High Confidence | Pending Review | 7 | NWS, NWSA, NYT, TDAY |
| 58 | Recreational Products | Leisure | High Confidence | Pending Review | 25 | AS قد تكون Footwear & Accessories — AS, HAS, GOLF, MAT |
| 59 | Regional Banks | Banks - Regional | High Confidence | Pending Review | 260 | CM قد يكون Banks - Diversified — CM, NU, TFC/PI, TFC/PO |
| 60 | Savings Banks | Banks - Regional | High Confidence | Pending Review | 39 | TFSL, WSFS, CLBK, PFS |
| 61 | Specialty Insurance | Insurance - Specialty | High Confidence | Pending Review | 12 | FNF, ORI, FAF, ESNT |
| 62 | Textiles | Textile Manufacturing | High Confidence | Pending Review | 5 | AIN, MAGN, UFI, CULP |
| 63 | Tools & Hardware | Tools & Accessories | High Confidence | Pending Review | 5 | ALLE أمن وحماية — SNA, SWK, ALLE, EML |
| 64 | Trucking | Trucking | High Confidence | Pending Review | 21 | الاسم مطابق، وJBHT قد تكون Integrated Freight — ODFL, XPO, JBHT, FDXF |
| 65 | Trucks/Construction/Farm Machinery | Farm & Heavy Construction Machinery | High Confidence | Pending Review | 31 | WAB سكك — CAT, DE, PCAR, WAB |
| 66 | Water Utilities | Utilities - Regulated Water | High Confidence | Pending Review | 11 | AWK, WTRG, AWR, CWT |
| 67 | Wireless Telecommunications | Telecom Services | High Confidence | Pending Review | 16 | VZ, TMUS, T/PA, T/PC |
| 68 | Agricultural Commodities/Milling | Farm Products | Agricultural Inputs | Packaged Foods | Approximate Match | Needs Manual Decision | 31 | ADM/BG تجارة محاصيل، CTVA بذور ومبيدات، PPC دواجن — ADM, BG, PPC, CTVA |
| 69 | Air Freight/Couriers | Integrated Freight & Logistics | Internet Content & Information | Approximate Match | Needs Manual Decision | 28 | UPS/FDX شحن، وDASH توصيل عبر تطبيق — UPS, DASH, FDX, EXPD |
| 70 | Alternative Power Generation | Utilities - Renewable | Utilities - Independent Power Producers | Utilities - Diversified | Approximate Match | Needs Manual Decision | 12 | TLN منتج طاقة مستقل، ENLT/CWEN متجددة — BIP, TLN, ENLT, CWEN |
| 71 | Apparel/Footwear | Apparel Manufacturing | Footwear & Accessories | Approximate Match | Needs Manual Decision | 34 | NKE/DECK أحذية، RL/LULU ملابس — NKE, RL, LULU, DECK |
| 72 | Auto Parts: OEM | Specialty Industrial Machinery | Auto Parts | Approximate Match | Needs Manual Decision | 33 | الاسم قطع سيارات، لكن ITW/CMI/ITT آلات صناعية — ITW, CMI, ITT, MGA |
| 73 | Beverages: Alcoholic | Beverages - Brewers | Beverages - Wineries & Distilleries | Approximate Match | Needs Manual Decision | 10 | صناعتان في FINVIZ — STZ, BF.A, BF.B, TAP.A |
| 74 | Biotechnology | Biotechnology | Drug Manufacturers - General | Diagnostics & Research | Approximate Match | Needs Manual Decision | 285 | الاسم مطابق، لكن AMGN/GILD شركات أدوية كبرى وNTRA تشخيص — AMGN, GILD, MRNA, NTRA |
| 75 | Broadcasting | Broadcasting | Entertainment | Approximate Match | Needs Manual Decision | 15 | الاسم مطابق، لكن FOXA/SIRI قد تكون Entertainment في FINVIZ — FOXA, FOX, SIRI, NXST |
| 76 | Casinos/Gaming | Resorts & Casinos | Gambling | Entertainment | Approximate Match | Needs Manual Decision | 16 | LVS كازينوهات، FLUT مراهنات، FWONK الفورمولا 1 — FWONK, FWONA, LVS, FLUT |
| 77 | Chemicals: Major Diversified | Chemicals | Specialty Chemicals | Approximate Match | Needs Manual Decision | 12 | DD, SOLS, ESI, PRM |
| 78 | Chemicals: Specialty | Specialty Chemicals | Chemicals | Approximate Match | Needs Manual Decision | 55 | LIN/ECL/APD متخصصة، DOW عامة — LIN, ECL, APD, DOW |
| 79 | Coal | Coking Coal | Thermal Coal | Approximate Match | Needs Manual Decision | 10 | فحم الكوك في المواد الأساسية، والحراري في الطاقة: قطاعان مختلفان في FINVIZ — HCC, CNR, ARLP, BTU |
| 80 | Commercial Printing/Forms | Specialty Business Services | Business Equipment & Supplies | Entertainment | Approximate Match | Needs Manual Decision | 11 | WMG موسيقى، CMPR طباعة — WMG, CMPR, DLX, EBF |
| 81 | Computer Communications | Communication Equipment | Software - Infrastructure | Approximate Match | Needs Manual Decision | 11 | RDWR أمن شبكات، SILC معدات — RDWR, ALLT, SMRT, SILC |
| 82 | Computer Processing Hardware | Computer Hardware | Communication Equipment | Approximate Match | Needs Manual Decision | 18 | DELL/HPQ عتاد حاسب، HPE قد تكون Communication Equipment — DELL, HPE, HPE/PC, HPQ |
| 83 | Consumer Sundries | Household & Personal Products | Approximate Match | Needs Manual Decision | 4 | عينة صغيرة (4) غير متجانسة — CENTA, CENT, DOGZ, FMFC |
| 84 | Contract Drilling | Oil & Gas Drilling | Oil & Gas Equipment & Services | Approximate Match | Needs Manual Decision | 10 | RIG/NE حفر، لكن SLB/BKR خدمات ومعدات — SLB, BKR, RIG, NE |
| 85 | Data Processing Services | Software - Application | Consulting Services | Staffing & Employment Services | Engineering & Construction | Approximate Match | Needs Manual Decision | 63 | PAYX رواتب، VRSK بيانات، J هندسة، TYL برمجيات — PAYX, VRSK, J, TYL |
| 86 | Drugstore Chains | Pharmaceutical Retailers | Healthcare Plans | Approximate Match | Needs Manual Decision | 2 | CVS في FINVIZ ضمن Healthcare Plans — CVS, GRDN |
| 87 | Electrical Products | Specialty Industrial Machinery | Electrical Equipment & Parts | Communication Equipment | Utilities - Renewable | Approximate Match | Needs Manual Decision | 71 | GEV/ETN/AME/LITE أنشطة مختلفة؛ أفضل صناعة هذا الأسبوع Electrical Equipment & Parts لا تقابلها صناعة واحدة — GEV, ETN, LITE, AME |
| 88 | Electronic Equipment/Instruments | Scientific & Technical Instruments | Specialty Industrial Machinery | Approximate Match | Needs Manual Decision | 41 | KEYS/FTV أجهزة قياس، EMR آلات صناعية — EMR, KEYS, Q, FTV |
| 89 | Electronic Production Equipment | Electrical Equipment & Parts | Semiconductor Equipment & Materials | Electronic Components | Approximate Match | Needs Manual Decision | 28 | VRT/BE معدات كهربائية، TER معدات رقائق، FLEX تصنيع إلكتروني — VRT, BE, TER, FLEX |
| 90 | Electronics/Appliances | Furnishings, Fixtures & Appliances | Consumer Electronics | Entertainment | Approximate Match | Needs Manual Decision | 20 | SN أجهزة منزلية، SONO إلكترونيات، IMAX ترفيه — SN, IMAX, SONO, WHR/PA |
| 91 | Finance/Rental/Leasing | Credit Services | Rental & Leasing Services | Approximate Match | Needs Manual Decision | 125 | V/MA/AXP دفع وائتمان، URI تأجير معدات — V, MA, AXP, URI |
| 92 | Food: Meat/Fish/Dairy | Farm Products | Packaged Foods | Approximate Match | Needs Manual Decision | 8 | TSN, JBS, MICC, HRL |
| 93 | Food: Specialty/Candy | Confectioners | Beverages - Non-Alcoholic | Specialty Chemicals | Packaged Foods | Approximate Match | Needs Manual Decision | 38 | PEP مشروبات، MDLZ/HSY حلويات، IFF نكهات — PEP, MDLZ, HSY, IFF |
| 94 | Forest Products | Lumber & Wood Production | Building Products & Equipment | Approximate Match | Needs Manual Decision | 5 | TREX/LPX منتجات بناء — LPX, TREX, WFG, UFPI |
| 95 | Gas Distributors | Oil & Gas Midstream | Utilities - Regulated Gas | Utilities - Diversified | Approximate Match | Needs Manual Decision | 23 | الاسم توزيع غاز، لكن TRGP/OKE/CQP أنابيب ونقل — TRGP, OKE, SRE, CQP |
| 96 | Home Furnishings | Furnishings, Fixtures & Appliances | Approximate Match | Needs Manual Decision | 17 | PATK/ARHS قد تكون في صناعات أخرى — SGI, PATK, ARHS, MBC |
| 97 | Hotels/Resorts/Cruise lines | Lodging | Travel Services | Approximate Match | Needs Manual Decision | 20 | MAR/HLT فنادق، ABNB/RCL سفر — MAR, ABNB, RCL, HLT |
| 98 | Industrial Machinery | Specialty Industrial Machinery | Semiconductor Equipment & Materials | Building Products & Equipment | Approximate Match | Needs Manual Decision | 102 | AMAT/LRCX معدات رقائق، PH آلات، TT تكييف — AMAT, LRCX, PH, TT |
| 99 | Information Technology Services | Information Technology Services | Software - Infrastructure | Approximate Match | Needs Manual Decision | 85 | الاسم مطابق، لكن NET/FTNT برمجيات بنية تحتية — IBM, ACN, NET, FTNT |
| 100 | Internet Software/Services | Internet Content & Information | Software - Application | Software - Infrastructure | Approximate Match | Needs Manual Decision | 77 | GOOGL محتوى إنترنت، وبقية الـ77 مختلطة — GOOGM, GOOGN, GOOGL, GOOG |
| 101 | Investment Managers | Asset Management | Capital Markets | Approximate Match | Needs Manual Decision | 83 | MS/PE, MS/PK, MS/PL, MS/PF |
| 102 | Marine Shipping | Marine Shipping | Oil & Gas Midstream | Approximate Match | Needs Manual Decision | 69 | الاسم مطابق، لكن ناقلات النفط مثل FRO قد تكون Midstream في FINVIZ — FRO, KEX, MATX, CMBT |
| 103 | Media Conglomerates | Entertainment | Approximate Match | Needs Manual Decision | 2 | عينة 2 — SPHR, THH |
| 104 | Medical Specialties | Medical Devices | Medical Instruments & Supplies | Diagnostics & Research | Approximate Match | Needs Manual Decision | 202 | TMO/DHR تشخيص وأبحاث، ABT/ISRG أجهزة — TMO, ABT, DHR, ISRG |
| 105 | Medical/Nursing Services | Medical Care Facilities | Diagnostics & Research | Medical Instruments & Supplies | Approximate Match | Needs Manual Decision | 55 | LH مختبرات، BTSG/EHC مرافق — LH, SOLV, BTSG, EHC |
| 106 | Metal Fabrication | Metal Fabrication | Tools & Accessories | Other Industrial Metals & Mining | Approximate Match | Needs Manual Decision | 18 | الاسم مطابق، لكن RBC وUSAR في صناعات أخرى — RBC, MLI, VMI, USAR |
| 107 | Miscellaneous Manufacturing | Building Products & Equipment | Leisure | Security & Protection Services | Approximate Match | Needs Manual Decision | 12 | WMS, AWI, BRC, YETI |
| 108 | Multi-Line Insurance | Insurance - Property & Casualty | Insurance - Diversified | Approximate Match | Needs Manual Decision | 50 | PGR/ALL تأمين ممتلكات — PGR, ALL/PB, ALL/PJ, ALL/PI |
| 109 | Other Consumer Services | Travel Services | Leisure | Personal Services | Approximate Match | Needs Manual Decision | 34 | BKNG/EXPE سفر، SCI خدمات جنائز — BKNG, EXPE, LTH, SCI |
| 110 | Other Metals/Minerals | Copper | Uranium | Other Industrial Metals & Mining | Approximate Match | Needs Manual Decision | 68 | SCCO/FCX نحاس، CCJ يورانيوم (قطاع الطاقة في FINVIZ) — SCCO, FCX, CCJ, TECK |
| 111 | Packaged Software | Software - Application | Software - Infrastructure | Approximate Match | Needs Manual Decision | 342 | أكبر صناعة لأسهم أبو خالد؛ تنقسم في FINVIZ إلى تطبيقات وبنية تحتية — MSFT, ANT, PLTR, PANW |
| 112 | Pharmaceuticals: Major | Drug Manufacturers - General | Biotechnology | Approximate Match | Needs Manual Decision | 310 | LLY/JNJ أدوية كبرى، وأغلب الـ310 شركات تقنية حيوية صغيرة — LLY, JNJ, ABBV, MRK |
| 113 | Pharmaceuticals: Other | Biotechnology | Drug Manufacturers - Specialty & Generic | Approximate Match | Needs Manual Decision | 25 | RVMD, BHC, CRON, AVBP |
| 114 | Precious Metals | Gold | Silver | Other Precious Metals & Mining | Approximate Match | Needs Manual Decision | 72 | ثلاث صناعات في FINVIZ — NEM, AEM, WPM, B |
| 115 | Property/Casualty Insurance | Insurance - Property & Casualty | Insurance - Diversified | Approximate Match | Needs Manual Decision | 48 | BRK متنوعة، CB/TRV ممتلكات — BRK.B, BRK.A, CB, TRV |
| 116 | Pulp & Paper | Paper & Paper Products | Packaging & Containers | Approximate Match | Needs Manual Decision | 4 | IP/AVY تغليف — IP, AVY, SLVM, CLW |
| 117 | Real Estate Development | Real Estate Services | Real Estate - Development | Approximate Match | Needs Manual Decision | 51 | الاسم تطوير، لكن CBRE/JLL/COMP خدمات عقارية — CBRE, JLL, COMP, FSV |
| 118 | Real Estate Investment Trusts | REIT - Diversified | REIT - Healthcare Facilities | REIT - Hotel & Motel | REIT - Industrial | REIT - Mortgage | REIT - Office | REIT - Residential | REIT - Retail | REIT - Specialty | Approximate Match | Needs Manual Decision | 332 | تسع صناعات في FINVIZ — WELL, PLD, EQIX, AMT |
| 119 | Services to the Health Industry | Diagnostics & Research | Approximate Match | Needs Manual Decision | 3 | عينة 3 — DGX, ASTH, NRC |
| 120 | Specialty Stores | Discount Stores | Specialty Retail | Auto & Truck Dealerships | Approximate Match | Needs Manual Decision | 64 | WMT/COST/TGT متاجر مخفضة، CVNA سيارات — WMT, COST, TGT, CVNA |
| 121 | Specialty Telecommunications | Telecom Services | Communication Equipment | Approximate Match | Needs Manual Decision | 7 | SPCX, ASTS, IRDM, ITRN |
| 122 | Telecommunications Equipment | Communication Equipment | Consumer Electronics | Scientific & Technical Instruments | Approximate Match | Needs Manual Decision | 32 | CSCO/MSI معدات اتصالات، AAPL إلكترونيات استهلاكية، GRMN أجهزة — AAPL, CSCO, MSI, GRMN |
| 123 | Wholesale Distributors | Industrial Distribution | Auto Parts | Approximate Match | Needs Manual Decision | 71 | GWW/FAST/FERG توزيع صناعي، GPC قطع سيارات — GWW, FAST, FERG, GPC |
| 124 | Financial Conglomerates | — | Unmatched | Unmatched - Manual Review | 382 | الاسم موجود في FINVIZ، لكن أغلب الـ382 أسهم ممتازة وأدوات لشركات من أنشطة أخرى — STRK, STRF, STRC, STRD |
| 125 | General Government | — | Unmatched | Unmatched - Manual Review | 2 | جهات حكومية — TVC, TVE |
| 126 | Investment Trusts/Mutual Funds | — | Unmatched | Unmatched - Manual Review | 101 | صناديق وأدوات استثمار، وTPL/VNOM نفط — TPL, VNOM, BXSL, PSUS |
| 127 | Miscellaneous | — | Unmatched | Unmatched - Manual Review | 4 | AGXI, GAME, DSY, DAIC |
| 128 | Miscellaneous Commercial Services | — | Unmatched | Unmatched - Manual Review | 152 | خليط: SHOP برمجيات، PYPL ائتمان، CTAS خدمات أعمال — SHOP, CTAS, PYPL, VYLR |
| 129 | Other Transportation | — | Unmatched | Unmatched - Manual Review | 13 | خليط: UBER تطبيق، PFGC توزيع غذاء، SARO طيران — UBER, PFGC, SARO, LYFT |

## صناعات FINVIZ التي لا تقابلها صناعة مؤكدة (81 من 144)
بعد اعتماد Exact وHigh فقط، تقابل 63 صناعة في FINVIZ صناعة في TradingView، وتبقى 81 بلا مقابل حتى تقرر في الصفوف التقريبية. إذا جاءت إحداها أفضل صناعة في الأسبوع، يكتب المحرك "لا مقابل معتمد" ولا يخمّن. أهمها لأسهم أبو خالد:
- Software - Application، Software - Infrastructure، Electrical Equipment & Parts، Semiconductor Equipment & Materials، Communication Equipment، Consumer Electronics، Scientific & Technical Instruments، Biotechnology، Drug Manufacturers - General، Diagnostics & Research، Medical Devices، Information Technology Services، Internet Content & Information، Copper، Uranium، Gold، Silver، Solar

القائمة كاملة حسب قطاع FINVIZ:
- **Basic Materials:** Chemicals، Coking Coal، Copper، Gold، Lumber & Wood Production، Other Industrial Metals & Mining، Other Precious Metals & Mining، Paper & Paper Products، Silver
- **Communication Services:** Broadcasting، Electronic Gaming & Multimedia، Internet Content & Information
- **Consumer Cyclical:** Apparel Manufacturing، Auto & Truck Dealerships، Furnishings, Fixtures & Appliances، Gambling، Lodging، Luxury Goods، Personal Services، Recreational Vehicles، Resorts & Casinos، Travel Services
- **Consumer Defensive:** Beverages - Brewers، Beverages - Wineries & Distilleries، Confectioners، Education & Training Services، Farm Products
- **Energy:** Oil & Gas Drilling، Thermal Coal، Uranium
- **Financial:** Asset Management، Credit Services، Financial Conglomerates، Insurance - Diversified، Insurance - Property & Casualty، Insurance - Reinsurance، Mortgage Finance، Shell Companies
- **Healthcare:** Biotechnology، Diagnostics & Research، Drug Manufacturers - General، Health Information Services، Medical Devices، Medical Instruments & Supplies، Pharmaceutical Retailers
- **Industrials:** Airports & Air Services، Consulting Services، Electrical Equipment & Parts، Industrial Distribution، Integrated Freight & Logistics، Marine Shipping، Metal Fabrication، Pollution & Treatment Controls، Rental & Leasing Services، Security & Protection Services، Specialty Business Services، Specialty Industrial Machinery
- **Real Estate:** Real Estate - Development، Real Estate - Diversified، Real Estate Services، REIT - Diversified، REIT - Healthcare Facilities، REIT - Hotel & Motel، REIT - Industrial، REIT - Mortgage، REIT - Office، REIT - Residential، REIT - Retail، REIT - Specialty
- **Technology:** Communication Equipment، Consumer Electronics، Information Technology Services، Scientific & Technical Instruments، Semiconductor Equipment & Materials، Software - Application، Software - Infrastructure، Solar
- **Utilities:** Utilities - Diversified، Utilities - Independent Power Producers، Utilities - Regulated Gas، Utilities - Renewable

## قراءة هذا الأسبوع (مثال فقط)
- أفضل قطاع في FINVIZ: Technology، وأفضل صناعة فيه Computer Hardware (+18.50%). مقابلها في TradingView: Computer Peripherals (High Confidence: ANET، STX، WDC، SNDK)، وComputer Processing Hardware (تقريبية: DELL، HPQ، HPE).
- أفضل صناعة في السوق كله Electrical Equipment & Parts (+20.48%) **لا مقابل مؤكد لها**: شركاتها في TradingView موزعة بين Electrical Products وElectronic Production Equipment وElectronic Components.

## الضوابط
- لا Screener ولا صفحات أسهم FINVIZ، ولا محاولة لتجاوز robots.txt.
- بيانات TradingView الأصلية لم تتغير؛ المقابلة في ملفات جديدة تحت mapping/.
- المرشح الأساسي (nominate.py) وقواعد الدخول والخروج والمهام اليومية لم تتغير، ولن تقرأ المحرك قبل موافقتك.
- السوق السعودي خارج هذا الجدول: FINVIZ أمريكي فقط، والسعودي يبقى على مؤشرات قطاعات تداول.