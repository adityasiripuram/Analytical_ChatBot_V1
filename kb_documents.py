# ==============================================
# 📚 KNOWLEDGE BASE DOCUMENTS (CLEAN VERSION)
# ==============================================

DEFAULT_KB_DOCUMENTS = [
    # ==============================
    # 1️⃣ SCHEMAS — CORE TABLES
    # ==============================

    # RAWDealers (Dealer Master)
    {
        "id": "schema_rawdealers",
        "text": """
Table: RAWDealers
Columns:
- ContactId (PK)
- DealerShopName
- DealerName
- StateName
- DistrictName
- MobileNumber
- LastVisitedDate
... other columns ...
"""
    },

    # RAWDealersSale (Dealer Transactions)
    {
        "id": "schema_rawdealerssale",
        "text": """
Table: RAWDealersSale
Columns:
- ID (int)
- ContactID (nvarchar, FK to RAWDealers.ContactId)
- Sale (decimal)
- Collection (decimal)
- Month (int)
- Year (int)
- [Product/Brand] (nvarchar)
- CreateDate (datetime)
- UpdateDate (datetime)
"""
    },

    # Farmers Table
    {
        "id": "schema_rawtblfarmers",
        "text": """
Table: RawTblFarmers
Columns:
- FarmerID (PK)
- FarmerName
- StateName
- DistrictName
- LeadFarmer (bit: 1=Lead Farmer, 0=Non Lead)
- IsHNF (bit: 1=HNF Farmer, 0=Non HNF Farmer)
- CreatedDate
"""
    },

    # Farmer Crops Table
    {
        "id": "schema_rawtblfarmercrops",
        "text": """
Table: RawTblFarmerCrops
Columns:
- FarmerID (bigint) — foreign key to RawTblFarmers.FarmerID
- CropName (varchar) — name of the crop
- Acreages (decimal) — total area cultivated for the crop in acres
- SeasonName (varchar) — season name
- ServerCreatedDate (datetime) — record creation timestamp
"""
    },

    # Retailer Table
    {
        "id": "schema_rawretailer",
        "text": """
Table: RAWRetailer
Columns:
- ContactID (PK)
- RetailerShopName
- MobileNumber
- StateName
- DistrictName
- MandalName
- CreatedDate
- LastVisitedDate
"""
    },

    # Activities Table
    {
        "id": "schema_rawtblactivities",
        "text": """
Table: RawTblActivities
Columns:
- ActivityID (PK)
- SegmentValue
- CustomerTypeID (1=Farmer, 2=Retailer, 3=Dealer)
- ExecutionDate
- ActivityTypeID
- Remarks
"""
    },

    # ==============================
    # 2️⃣ RELATIONSHIPS
    # ==============================
    {
        "id": "relationships",
        "text": """
Relationships:
- RAWDealers.ContactID = RAWDealersSale.ContactID
- RawTblFarmers.FarmerID = RawTblFarmerCrops.FarmerID
- RawTblActivities.SegmentValue + CustomerTypeID:
   (1) → RawTblFarmers.RespondentNo
   (2) → RAWRetailer.ContactID
   (3) → RAWDealers.ContactID
"""
    },

    # ==============================
    # 3️⃣ DEALER — SALES QUERIES
    # ==============================

    {
        "id": "example_total_sales_for_dealer_year",
        "text": """
Example: Total sales for a specific dealer in a specific year
SELECT d.DealerShopName, SUM(s.Sale) AS TotalSales
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY d.DealerShopName;
"""
    },
    {
    "id": "example_monthly_sales_for_specific_dealer_with_monthname",
    "text": """
Example: Monthly sales trend for a specific dealer with month names
SELECT DATENAME(MONTH, DATEFROMPARTS(s.Year, s.Month, 1)) AS MonthName,
       SUM(s.Sale) AS TotalSales
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY DATENAME(MONTH, DATEFROMPARTS(s.Year, s.Month, 1)), s.Month
ORDER BY s.Month;
"""
},
{
    "id": "example_total_sales_by_year",
    "text": """
Example: Total sales for all dealers in a specific year
SELECT SUM(Sale) AS TotalSales
FROM RAWDealersSale
WHERE Year = {year};
"""
},

{
    "id": "example_monthly_sales_for_specific_dealer",
    "text": """
Example: Monthly sales trend for a specific dealer in a given year
SELECT s.Month,
       SUM(s.Sale) AS TotalSales
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY s.Month
ORDER BY s.Month;
"""
},

    {
        "id": "example_top5_dealers_by_sales_year",
        "text": """
Example: Top 5 dealers by total sales in a specific year
SELECT TOP 5 d.DealerShopName, SUM(s.Sale) AS TotalSales
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE s.Year = {year}
GROUP BY d.DealerShopName
ORDER BY TotalSales DESC;
"""
    },

    {
        "id": "example_monthly_sales_trend_by_year",
        "text": """
Example: Monthly sales trend for a given year
SELECT s.Month, SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
WHERE s.Year = {year}
GROUP BY s.Month
ORDER BY s.Month;
"""
    },

    {
        "id": "example_sales_and_collection_by_dealer_and_product_year",
        "text": """
Example: Total sales and collection for a specific product by each dealer in a specific year
SELECT d.DealerShopName,
       s.[Product/Brand],
       SUM(s.Sale) AS TotalSales,
       SUM(s.Collection) AS TotalCollections
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE s.Year = {year}
  AND s.[Product/Brand] LIKE '%{product_name}%'
GROUP BY d.DealerShopName, s.[Product/Brand]
ORDER BY TotalSales DESC;
"""
    },

    # ==============================
    # 4️⃣ DEALER — COLLECTION QUERIES
    # ==============================

    {
        "id": "example_total_collection_for_dealer_year",
        "text": """
Example: Total collection for a specific dealer in a specific year
SELECT d.DealerShopName, SUM(s.Collection) AS TotalCollections
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY d.DealerShopName;
"""
    },

    {
        "id": "example_top5_dealers_by_collection_year",
        "text": """
Example: Top 5 dealers by total collection in a specific year
SELECT TOP 5 d.DealerShopName, SUM(s.Collection) AS TotalCollections
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE s.Year = {year}
GROUP BY d.DealerShopName
ORDER BY TotalCollections DESC;
"""
    },

    # ==============================
    # 5️⃣ DEALER — SALES + COLLECTION COMBINED
    # ==============================

    {
        "id": "example_total_sales_and_collection_for_dealer_year",
        "text": """
Example: Total sales and collection for a specific dealer in a specific year
SELECT d.DealerShopName,
       SUM(s.Sale) AS TotalSales,
       SUM(s.Collection) AS TotalCollections
FROM RAWDealers d
JOIN RAWDealersSale s ON d.ContactID = s.ContactID
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY d.DealerShopName;
"""
    },

    {
        "id": "example_sales_collection_comparison_products",
        "text": """
Example: Compare total sales vs total collection across all products in a specific year
SELECT s.[Product/Brand],
       SUM(s.Sale) AS TotalSales,
       SUM(s.Collection) AS TotalCollections
FROM RAWDealersSale s
WHERE s.Year = {year}
GROUP BY s.[Product/Brand]
ORDER BY TotalSales DESC;
"""
    },

    # ==============================
    # 6️⃣ FARMER QUERIES (Existing)
    # ==============================

    {
        "id": "example_lead_farmer_count",
        "text": """
Example: Count of Lead Farmers
SELECT COUNT(*) AS LeadFarmerCount
FROM RawTblFarmers
WHERE LeadFarmer = 1;
"""
    },

    {
        "id": "example_hnf_farmer_count",
        "text": """
Example: Count of HNF Farmers
SELECT COUNT(*) AS HnfFarmerCount
FROM RawTblFarmers
WHERE IsHNF = 1;
"""
    },

    {
        "id": "example_highest_acreage_lead_farmer",
        "text": """
Example: Lead Farmer who is growing the highest total acreages.
SELECT TOP 1 f.FarmerName, SUM(c.Acreages) AS TotalAcreage
FROM RawTblFarmers f
JOIN RawTblFarmerCrops c ON f.FarmerID = c.FarmerID
WHERE f.LeadFarmer = 1
GROUP BY f.FarmerName
ORDER BY TotalAcreage DESC;
"""
    },

    {
        "id": "example_farmers_growing_by_crop",
        "text": """
Example: List all farmers who are growing a specific crop
SELECT DISTINCT f.FarmerName
FROM RawTblFarmers f
JOIN RawTblFarmerCrops c ON f.FarmerID = c.FarmerID
WHERE TRIM(c.CropName) COLLATE SQL_Latin1_General_CP1_CI_AI LIKE '%{crop_name}%';
"""
    },

    # ==============================
    # 7️⃣ ACTIVITIES QUERIES (Existing)
    # ==============================

    {
        "id": "example_total_activities_by_customer_type_year",
        "text": """
Example: Total number of activities grouped by customer type for a given year
SELECT
  CASE a.CustomerTypeID
    WHEN 1 THEN 'Farmer'
    WHEN 2 THEN 'Retailer'
    WHEN 3 THEN 'Dealer'
  END AS CustomerType,
  COUNT(a.ActivityAssignmentId) AS ActivityCount
FROM RawTblActivities a
WHERE YEAR(a.ExecutedDate) = {year}
GROUP BY a.CustomerTypeID;
"""
    },

    {
        "id": "example_top_activities_names_by_year",
        "text": """
Example: Top 10 most executed Activity Names in a given year
SELECT TOP 10 a.Activity_Name, COUNT(a.ActivityAssignmentId) AS ExecutionCount
FROM RawTblActivities a
WHERE YEAR(a.ExecutedDate) = {year}
GROUP BY a.Activity_Name
ORDER BY ExecutionCount DESC;
"""
    },
    # ==============================================
# 8️⃣ DEALER–TERRITORY MAPPING & TERRITORY-WISE SALES
# ==============================================

# 🔹 New Table Schema
{
    "id": "schema_rawdealermappingmaster",
    "text": """
Table: RawDealerMappingMaster
Columns:
- ContactId (nvarchar)
- TerritoryId (int)
- Territory (nvarchar)
- Region (nvarchar)
- Zone (nvarchar)
- BusinessUnit (nvarchar)
"""
},

# 🔹 New Relationships
{
    "id": "relationships_dealer_mapping",
    "text": """
Relationships:
- RAWDealers.ContactId = RAWDealersSale.ContactId
- RAWDealers.ContactId = RawDealerMappingMaster.ContactId
- RawDealerMappingMaster.Territory groups dealers under each business geography.
"""
},

# ==============================================
# 8.1️⃣ TERRITORY-WISE SALES (GENERAL)
# ==============================================

{
    "id": "example_total_sales_by_territory_year",
    "text": """
Example: Total sales aggregated by territory for a given year
SELECT m.Territory,
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RawDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
GROUP BY m.Territory
ORDER BY TotalSales DESC;
"""
},

{
    "id": "example_total_sales_by_region_year",
    "text": """
Example: Total sales aggregated by region for a given year
SELECT m.Region,
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RawDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
GROUP BY m.Region
ORDER BY TotalSales DESC;
"""
},

{
    "id": "example_total_sales_by_zone_year",
    "text": """
Example: Total sales aggregated by zone for a given year
SELECT m.Zone,
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RawDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
GROUP BY m.Zone
ORDER BY TotalSales DESC;
"""
},

# ==============================================
# 8.2️⃣ TERRITORY-WISE SALES BY DEALER
# ==============================================

{
    "id": "example_territory_sales_for_specific_dealer_year",
    "text": """
Example: Territory-wise total sales for a specific dealer in a given year
SELECT m.Territory,
       d.DealerShopName,
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
GROUP BY m.Territory, d.DealerShopName
ORDER BY TotalSales DESC;
"""
},

{
    "id": "example_territory_sales_for_specific_dealer_month",
    "text": """
Example: Territory-wise total sales for a specific dealer in a specific month and year
SELECT m.Territory,
       d.DealerShopName,
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE d.DealerShopName LIKE '%{dealer_name}%'
  AND s.Year = {year}
  AND s.Month = {month}
GROUP BY m.Territory, d.DealerShopName
ORDER BY TotalSales DESC;
"""
},

# ==============================================
# 8.3️⃣ TERRITORY-WISE SALES BY PRODUCT
# ==============================================

{
    "id": "example_territory_sales_for_product_year",
    "text": """
Example: Territory-wise sales for a specific product in a given year
SELECT m.Territory,
       s.[Product/Brand],
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
  AND s.[Product/Brand] LIKE '%{product_name}%'
GROUP BY m.Territory, s.[Product/Brand]
ORDER BY TotalSales DESC;
"""
},

{
    "id": "example_region_sales_for_product_year",
    "text": """
Example: Region-wise sales for a specific product in a given year
SELECT m.Region,
       s.[Product/Brand],
       SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
  AND s.[Product/Brand] LIKE '%{product_name}%'
GROUP BY m.Region, s.[Product/Brand]
ORDER BY TotalSales DESC;
"""
},

# ==============================================
# 8.4️⃣ TERRITORY-WISE SALES AND COLLECTION
# ==============================================

{
    "id": "example_territory_sales_and_collection_year",
    "text": """
Example: Territory-wise total sales and collection in a given year
SELECT m.Territory,
       SUM(s.Sale) AS TotalSales,
       SUM(s.Collection) AS TotalCollections
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
GROUP BY m.Territory
ORDER BY TotalSales DESC;
"""
},

{
    "id": "example_territory_sales_and_collection_by_product_year",
    "text": """
Example: Territory-wise total sales and collection for a specific product in a given year
SELECT m.Territory,
       s.[Product/Brand],
       SUM(s.Sale) AS TotalSales,
       SUM(s.Collection) AS TotalCollections
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
  AND s.[Product/Brand] LIKE '%{product_name}%'
GROUP BY m.Territory, s.[Product/Brand]
ORDER BY TotalSales DESC;
"""
},

# ==============================================
# 8.5️⃣ TERRITORY FILTERED DEALER LISTS
# ==============================================

{
    "id": "example_list_of_dealers_in_territory",
    "text": """
Example: List all dealers under a specific territory
SELECT DISTINCT d.DealerShopName, m.Territory, m.Region, m.Zone
FROM RAWDealers d
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE m.Territory LIKE '%{territory_name}%'
ORDER BY d.DealerShopName;
"""
},

{
    "id": "example_top_dealers_by_sales_in_territory",
    "text": """
Example: Top 10 dealers by total sales in a given territory and year
SELECT TOP 10 d.DealerShopName,
              m.Territory,
              SUM(s.Sale) AS TotalSales
FROM RAWDealersSale s
JOIN RAWDealers d ON s.ContactID = d.ContactID
JOIN RawDealerMappingMaster m ON d.ContactID = m.ContactId
WHERE s.Year = {year}
  AND m.Territory LIKE '%{territory_name}%'
GROUP BY d.DealerShopName, m.Territory
ORDER BY TotalSales DESC;
"""
},


]
