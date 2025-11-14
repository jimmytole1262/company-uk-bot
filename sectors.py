import pandas as pd

# Paste your full sector list here (exactly as you gave me)
sectors = """
3D printing
ACADEMY
Accommodation
Accountants
Accreditation
Activities of head offices
Administration
advertising
Advertising Services
Aerospace
Select Aesthetics Aesthetics
Agency
Agriculture
AI
Airlines and Aviation
Alternative Dispute Resolution
Amusement & Recreation
Analytics
Animal Farming
Animation and Post-production
Apparel
Appliances, Electrical, and Electronics Manufacturing
Architect
Armed Forces
Artist and Graphic Designers
Asset management and condition monitoring industry
Assisted Living
Auctioneer
Audio electronics
Auditing activities
Autorepair
Aviation & Aerospace
Bakeries
Banking
Barbers
BarsandPubs
Beauty
Beverages
Bicycle Sales & Repair
Biotechnology Research
Blast cleaning
Blogs
Boiler Installation
Bookkeeping activities
Bookstores
Boutique
Branding
Breweries
Broadcast Media Production and Distribution
Builders and Construction
Building Materials
Business Consulting
Business support services
Butchers
CafeandCoffee shops
Call Center
Canmaking industry
Capital Markets
Car Dealer
Carbon Management & Sustainability Consultancy
Care
Cargo Handling for Water Transport Activities
Carpenters
Carpet installer
Catering Services
Certification agency
Change-Management and Business Transformation
Charities and Nonprofits
Chemical Manufacturing
Chief Brand Products
Childcare Services
Chimney
CinemasandTheatres
Civic and Social Organizations
Civil engineering
Claims
Cleaning
Climate Change Solutions
Clinical research and development
Closed End Investments
Clothing StoresandApparel
Cloud Computing and IT Services & Consulting
Club
Coach
Collaborate
Collective
Combined office administrative service activities
Commercial and Industrial Machinery Maintenance
Commissioning
Communications Services
Community Services
company secretarial services
Components Manufacturing
Computer and Network Security
Concierge
Concrete product supplier
Construction
Consulting
Consumer Goods
Consumer Services
Content Marketing
Contractor
Control, and Distribution
Convenience Stores
Corporate office
Cosmetics
Costume Jewellery
Counselling Services
Courier & Logistics
Craft Supplies & Handmade Goods
Crane service
Creative Services
Crypto
Culture
Cybersecurity
Dairy
Dance studio
Data
Dealerships
decorating services.
Defense and Space Manufacturing
Deliveryandcourier services
Dental
Design Services
Development of building projects
Digital marketing
Direct business operations
Disinfection Services
Dispensing Chemist in Specialised Stores
Displays
Distilling
Distributor
Diversified
Document Management
Dog Accessories Shop
Dormant company
Drilling
Driving Instructors
Dry cleaner
e-commerce
E-Learning Providers
Economics
Education
Electricians
Embedded Software Products
Emergency services
Emerging markets
Employment placement and recruitment
EnergyandService
Engagement
Engineers
Entertainment
Entrepreneur
Environmental Services
Epoxy resin flooring
Equestrian
Equipment supplier
Equity Principals
Estate Agents
Events Services
Executive Offices
Exhibition & Event Services
Experts LP
Extension Specialist
Eye Care and Optometrists
Fabrication
Facilities services
Family Services
farming
Fashion
Fencing
Film
Financial Services
Fine Art
finishing
Fintech
Fire Protection
Fireplace store
Fitness,Pts and Coaching
Flooring contractor
Florists
Food and Beverage Services
Food Truck
Foster care
Foundations and framing
Franchise Services
Free company information
Freight and Logistics
Fundraising
Funeral Services
Furnitures
Gambling
Garages
Gardeners
Garment
Gas Engineer
Gas System Boiler Installations
Gates & Railings
General Business
Glass, Ceramics and Concrete Manufacturing
Glazing
Golf Courses and Country Clubs
Government administration
Granite supplier
Graphic Design
Ground Passenger Transportation
Growing of cereals
Gyms
Hair and Beauty
Handmade Crafts
Handyman Services
Healthcare
Heating, ventilating and air conditioning service
Holding company
Holiday and collective accommodation
Homecare
Homeware
Hospitality
Hotels
Housing and Community Development
Human resources Services
HVAC
Hydraulic equipment supplier
Ice
Immigration
Import and Export Traders
incorporation
Incubation
independent estate agency
Individual and Family Services
Indoor amusement and recreation
Industrial Machinery Manufacturing
Industrials
Information Services
Information Technology
Information Technology & Services
Information technology consultancy
Infrastructure
inherent leadership
Innovation and Technology
Inspection and Surveying
Installation of industrial machinery and equipment
Insurance
Integrated Facility Management
Interior Design
International Trade and Development
Internet Publishing
Investment Management.
IT Services and IT Consulting
IT ServicesandSupport
Jewelry
Joinery installation
kennels and cattery services
Kitchen Design & Installation
Lab Equipment, Funding and Programs
Landscaping services
Language School
Laundry
Lawyers and SolicitorsandBarristers
Leasing
Legal Services
Leisure, travel & tourism
Letting Agent
Livestock Farming
Local business
Luxury Goods & Jewelry
Machinery
Maintenance and repair of motor vehicles
Management Consultancy
Manufacturing
Maritime
Marketing
Massages
Mechanics
Media
Medical Practices
Mining
Mixed Farming
Mobile phone repair shop
Motor Vehicle Manufacturing
Movies, Videos, and Sound
Multi Sector Company
Museums & institutions
Musicians
Nanotechnology Research
Nature of Business
Non-profit Organizations
nuclear consulting and training
Office Furniture and Fixtures Manufacturing
Oil and Gas
Operation of sports facilities
Optometry and audiology
Organizations
Outsourcing and Offshoring Consulting
Overseas entity
Owner, Ingatestone Developments
Packaging and Containers Manufacturing
Painting
Party supplies
Performing arts
Personal Care Product Manufacturing
Pest Control
Pet Supplies
Petroleum & natural gas
Pharmacies
Philanthropic Fundraising Services
Phone Accessories
Photo Studio
Physios
Pilates
Pipe supplier
Planning
Plant and machinery
Plasterers
Plastics Manufacturing
Plumbers
Politics
Polling
Polyester Staple Fibre
Popular desserts
Poultry farm
Power Generation
Precious Metals & Bullion Dealer
Premixed concrete supply industry
Primary and Secondary Education
Primary standard industrial
Printing & Publishing
Private Equity Principals
Private limited Company
Production
Professional Training and Coaching
Program Development
Property management
Public Relations and Communications Services
Public safety
Publishing
Quantity surveying activities
Radiology
Rail Transportation
Raising of poultry
Real Estate
Recording studio
recovery
Recruitment
Recumbent Tricycles & Cycling Equipment Manufacturing
Recycling
Relations and Communications
Religious Institutions
Relocation services,
Remediation activities
Removals
Renewable Energy Power Generation
Renovation Contractors
Renting and leasing
Repair and Maintenance
Research Services
Residential Building Construction
Residents Property Management
Resources Services
Restaurants
Restaurants and Pub Food
Restoration
Retail
Risk and Damage Evaluation
Robotics
Roofing activities
Rubber Products Manufacturing
Safety compliance
Sale of used cars and light motor vehicles
sales of building materials
Salon
Scaffolding
Scientific and technical activities
Security and Investigations
Semiconductors
Service
Shipbuilding
Sightseeing Transportation
Silviculture and other forestry activities
Skatepark
Skills & knowledge
Skip and Clearance
social work activities
Software Development
Solar
Solicitors
Sound recording and music publishing
Space Research and Technology
Specialised
Specialty Food Store
Spectator Sports
Staffing and Recruiting
Stationery and writing instruments industry
submarine cable and pipeline surveyance
subsidiary with a parent company,
Supply Chain
Supported Homes and Assisted Living
Systems Integration
Tailor
Takeaways
Talent agency
Tattoo Shop
tax & accounting
Taxi, Lift and Chauffeurs
Technical activities
Technology, Information and Internet
Telecommunications
Textile Manufacturing
Theatre
Tillers
Timber Supplier
Traders
Trainer
Transport
Travel Agents
Utilities
Vehicle Recovery and Repair
Valuer and Auctioneer
Venture Capital and Private Equity Principals
Veterinarian
Vintage and Thrift Stores
Vitamins and supplements
Warehousing and Storage
Waste Collection
Web Development
Wedding Services
Wellness
Wholesale
Wine & Spirits
Wireless Services
Yoga, meditation and pilates
"""

# Clean & split
sector_list = [s.strip() for s in sectors.split("\n") if s.strip()]

# Create DataFrame
df = pd.DataFrame(sector_list, columns=["Sector"])

# Save to Excel
output_path = r"D:\Work\Tole\COMPANIES\sectors.xlsx"
df.to_excel(output_path, index=False)
print(f"✅ Created sectors file at: {output_path}")
