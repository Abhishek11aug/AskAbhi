# Abhishek Goyal — Professional Experience Knowledge Base

## Professional summary
Abhishek Goyal is a software development engineer at TBO.COM, working on backend systems for hotel distribution, supplier integration, hotel and room content, mapping, search, automation and observability. He interned from January to May 2025 and joined full-time as SDE I in June 2025. His work involves Go, OpenSearch, Aerospike, Kafka, AWS services and external API integrations.

## Hotel mapping (HM) and supplier integration — internship
### Business problem
Travel platforms receive hotel inventory from multiple suppliers. The same physical property can have different supplier-specific identifiers, names, addresses and contact information. Hotel mapping connects supplier hotel records to a canonical TBO hotel identity so that inventory from different suppliers is associated with the correct property. Missing mappings reduce supplier coverage, while incorrect mappings can result in bookings at the wrong property.

### Rule-based hotel matching engine
Abhishek worked on a rule-based supplier hotel mapping engine that evaluates multiple attributes rather than relying on exact hotel name equality. The primary matching attributes are hotel name, address, latitude and longitude. Secondary attributes include communication email address, phone number and fax number. Contact attributes provide additional evidence for property identity.

### Hotel mapping scoring and decision workflow
1. Evaluate the supplier hotel record against a candidate TBO hotel record.
2. Apply fuzzy matching to hotel names and addresses to accommodate spelling differences, naming variations and differences in address formatting.
3. Compare the geographical coordinates of both properties. A configurable distance tolerance allows some variation in latitude and longitude. The permitted distance is controlled through metadata rather than a single universal distance rule.
4. Evaluate secondary contact attributes such as email, phone and fax as additional matching signals.
5. Deduct points from the candidate's matching score for failed checks. Multiple failed checks progressively reduce the score.
6. If the resulting score falls below the configured acceptance threshold, treat the candidate as a different property rather than accepting the mapping. Candidates meeting the threshold qualify under the scoring rule.

This is a rule-based, multi-attribute scoring approach combining fuzzy textual similarity, geographical proximity and contact information. The score threshold balances supplier coverage against the risk of mapping different physical properties together.

### Hotel mapping contribution and impact
Abhishek contributed to the rule-based supplier mapping engine, supplier coverage improvements and automated booking validation. The rule-based mapping engine reduced revenue leakage to 15%. His reported achievements include expanding supplier coverage from two to seven or more suppliers and unlocking over $5 million in bookings. The $5 million figure represents bookings unlocked, not profit or personal revenue.

## Room mapping (RM) and revenue protection — full-time
### Business problem and dependency on hotel mapping
A hotel can expose different supplier-specific room identifiers and room names for equivalent room products. Conversely, two rooms with similar names can have materially different features. Room mapping establishes equivalence between supplier rooms and TBO rooms within the same hotel. Correct hotel mapping is a prerequisite: a supplier room must first belong to a supplier hotel mapped to the corresponding TBO hotel before room-level matching can take place.

### Room attribute extraction and scoring
Abhishek worked on a room mapping approach that derives meaningful components from supplier and TBO room names. The extracted components include occupancy, bedding, room type or category, views and amenities. The room mapping logic evaluates these components and uses room-name scoring to determine room equivalence. This approach accounts for differences in naming conventions while preserving meaningful differences between room products.

For example, the illustrative names “Deluxe King Room with Sea View” and “Deluxe Room - King Bed - Ocean View” may describe comparable room products. A Standard Room and a Deluxe Room, however, should not be treated as equivalent solely because both contain the word “Room.” Occupancy, bedding, room category, views and amenities provide additional matching evidence.

### Room mapping workflow
1. Establish the supplier hotel's mapping to the corresponding TBO hotel.
2. Identify supplier and TBO room records belonging to the mapped hotel.
3. Derive room-name components such as occupancy, bedding, room type, views and amenities.
4. Evaluate room names and their derived attributes through the room matching and scoring logic.
5. Associate equivalent supplier and TBO room records.
6. Validate mapping quality through daily checks of booked rooms and correct erroneous bookings when required.

### How incorrect room mapping causes revenue leakage
For example, a customer books a Deluxe Room, but an incorrect mapping associates it with a supplier's Standard Room. The supplier may then receive a booking for the lower-category room even though the customer paid for a Deluxe Room. The discrepancy can require a customer refund or other booking correction costs, resulting in revenue leakage. Correct room equivalence reduces the likelihood of such mismatches.

### Booking correction and revenue protection
The improved room mapping logic reduced incorrect room associations. In addition to preventive mapping improvements, the workflow includes daily verification of booked rooms. When an erroneous room mapping is identified, a replacement booking can be created using the correct mapping and the existing incorrect booking cancelled. This corrects the room product delivered to the customer. The correction workflow complements the mapping algorithm rather than replacing it.

Abhishek reported prevention of more than $100,000 in potential annual revenue leakage through room mapping optimization.

## Automated room selection scheduler
### Business problem
The number of rooms and hotels in the platform is large, making it impractical to run room mapping for every hotel simultaneously or rely entirely on manual hotel selection. Previously, the operations team manually supplied the list of hotels for which room mapping should run. This required repetitive effort and depended on manual prioritization.

### Abhishek's implementation
Abhishek automated the selection of hotels for room mapping runs through a priority-based scheduler. The scheduler selects eligible hotels using business-relevant criteria, including hotel star rating and booking demand, with emphasis on top-booked hotels. Hotels manually submitted by the team receive the highest priority, preserving the ability to handle urgent operational requests ahead of automatically selected hotels.

### Selection workflow
1. Check hotels manually submitted by the team and give those hotels the highest processing priority.
2. Automatically identify other hotels using prioritization criteria such as star rating and booking demand.
3. Select hotels for room mapping processing according to priority.
4. Run the room mapping workflow for the selected hotels without requiring the team to manually supply every hotel.

The scheduler automates hotel selection for room mapping; it does not itself determine whether two individual room products are equivalent. It reduced manual room-selection effort by approximately 80%.

## Daily booking validation scheduler — hotel and room mapping
### Business problem
Mapping errors can persist or emerge as supplier inventory changes. Validating actual bookings provides a targeted quality-control mechanism for records that have already been used in customer transactions.

### Implementation and operational workflow
Abhishek built a scheduler that validates hotel and room mappings associated with daily bookings. It identifies erroneous mappings and sends the relevant booking details to the operations team by email. The team can arrange suitable alternative bookings. For incorrect room mappings, the correction workflow can create a new booking with the correct mapping and cancel the original incorrect booking.

The scheduler performs post-booking validation on a daily basis. Its responsibility is identifying and reporting mapping errors; operational resolution and arranging alternatives are handled through the booking correction workflow. It is distinct from the automated room selection scheduler, which prioritizes hotels for mapping runs.

The booking validation work reportedly identified approximately four to five erroneous bookings per day with 95% accuracy and prevented over $200,000 in losses.

## Redundant room cleanup scheduler
### Business problem and implementation
Over time, room records can become inactive or lose their mapping associations. Retaining such unnecessary records increases the size of the database and the amount of data that downstream queries may need to process. Abhishek implemented a scheduled cleanup process that identifies inactive rooms or rooms whose mappings have been removed and deletes those redundant records from the database. This reduces unnecessary stored room data and improves query efficiency. The cleanup work reportedly improved query performance by 30%.

## Hotel mapping versus room mapping
Hotel mapping identifies the same physical property across TBO and suppliers using hotel name, address, geographical coordinates and secondary contact details. Room mapping identifies equivalent room products within an already mapped hotel using room-name components, occupancy, bedding, room type, views, amenities and scoring. Hotel mapping is therefore a prerequisite for room mapping. The room selection scheduler prioritizes hotels for processing, the booking validation scheduler detects errors in actual bookings, and the cleanup scheduler removes redundant room records. These components address different stages of mapping quality and operational efficiency.

## Automated supplier data ingestion — Microsoft Graph API
Supplier data previously required manual email handling. Abhishek integrated Microsoft Graph API to identify relevant emails using subject and attachment filters, extract supplier files and upload supplier data into the mapping pipeline. This saved approximately three days of manual effort per month.

## Hotel and room content API
Abhishek designed a configurable hotel and room content API supporting more than 100 attributes. Dynamic field selection allows consumers to request required attributes rather than receiving all available content. He reported more than 40% improvement in response time and approximately 70 ms p95 latency. He also worked on hotel/room content schemas and multilingual supplier-feed integration. Dynamic field selection reduces unnecessary response payload.

## Hotel content cache and search architecture
The hotel content service discussed by Abhishek uses Go, OpenSearch and SQL content sources, Aerospike caching and versioned content encoding/decoding. It exposes static hotel and room content and autocomplete functionality rather than live booking or rate functionality. Abhishek has worked with Aerospike as persistent cache-backed storage and has explored versioned key cleanup and operational scaling.

## Multilingual autosuggest and OpenSearch
Abhishek enhanced hotel and destination autosuggest using OpenSearch, supporting multilingual search and aliases across more than 8,000 cities. He implemented ASCII folding and name/alias query changes. ASCII folding helps match accented and unaccented forms; aliases enable alternative names to be searched. He investigated ranking changes after mapping and query changes, shard-level scoring differences and tie-breaking. He has discussed BM25, text versus keyword fields, shard-local relevance statistics, Lucene segments, refresh, flush and merge.

## Real-time feed blocking
Abhishek implemented a real-time feed-blocking system supporting city, country and star-rating criteria to prevent invalid bookings. The business purpose is to restrict unsuitable inventory from downstream availability or booking workflows.

## Audit logging and observability
Abhishek built an end-to-end audit logging pipeline using Kafka, AWS Glue, Amazon Timestream and Grafana. The pipeline supported real-time monitoring and reportedly reduced debugging time by 60%. Kafka transports audit events; Glue supports data processing; Timestream supports time-series storage and querying; Grafana supports visualization.

## Room Mapping Admin Portal authentication
Abhishek worked on Microsoft Entra ID single-tenant OIDC SSO for a room mapping administration portal, including PKCE, state/nonce validation, portal JWT sessions and secure session handling. DynamoDB user lookup and legacy-login compatibility were also discussed. Public responses should describe authentication principles and contribution without disclosing internal configuration, session parameters, secrets or operational details.

## Hotel Content MCP integration
Abhishek built a TypeScript/Node.js MCP server using the MCP SDK and Zod, exposing hotel search and static content retrieval tools for AI clients such as Cursor. The server uses stdio-based JSON-RPC communication, schema-validated tools, configurable API integration and response-size optimization. The tools enable natural-language-driven hotel content discovery. This integration is distinct from hotel mapping and live booking functionality.

## Technical knowledge and engineering discussions
Abhishek has discussed distributed locks using DynamoDB conditional writes, Kafka partitioning and consumer semantics, cache stampede prevention, Aerospike storage, EKS migration, readiness probes, load balancer behavior, database indexing and replication.

## Frequently asked questions
### How did Abhishek implement hotel mapping?
He worked on a rule-based matching engine that uses fuzzy matching on hotel names and addresses, metadata-controlled geographical distance tolerance for latitude and longitude, and secondary contact details such as email, phone and fax. Failed checks deduct points from the matching score. A candidate below the configured threshold is treated as a different property.

### Why is geographical distance tolerance configurable?
Supplier records for the same property can have slightly different coordinates. The mapping engine allows a distance tolerance controlled through metadata rather than requiring exact coordinate equality or applying one universal distance rule.

### What was the impact of the hotel mapping engine?
The rule-based engine reduced revenue leakage to 15%. Supplier coverage improvements expanded coverage from two to seven or more suppliers and unlocked over $5 million in bookings.

### How does room mapping work and why is hotel mapping required first?
The supplier hotel must first be mapped to the corresponding TBO hotel. Room names from the supplier and TBO are then analyzed to derive occupancy, bedding, room type, views and amenities. Room-name and attribute scoring help identify equivalent rooms within that property.

### How does incorrect room mapping cause revenue leakage?
A Deluxe Room may incorrectly map to a Standard Room, resulting in a lower-category room being booked for a customer who paid for a Deluxe Room. Refunds and correction costs create revenue leakage. Improved matching and daily booking verification reduce this risk. A replacement booking can be created with the correct mapping and the erroneous booking cancelled.

### How did Abhishek automate room selection?
Previously the team manually supplied hotel lists for room mapping runs. His scheduler automatically prioritizes hotels based on factors including star rating and booking demand. Manually submitted hotels receive the highest priority. The automation reduced manual effort by approximately 80%.

### How does the booking validation scheduler work?
The scheduler checks hotel and room mappings associated with daily bookings, identifies erroneous mappings and emails the operations team, which can arrange alternative bookings. The reported impact was approximately four to five erroneous bookings identified daily with 95% accuracy and over $200,000 in prevented losses.

### How did redundant room cleanup improve performance?
A scheduler removes inactive room records or rooms whose mapping associations have been removed, reducing unnecessary stored data. Query performance reportedly improved by 30%.

### What was Abhishek's contribution to room mapping?
He optimized the mapping workflow to prevent incorrect room associations and potential annual revenue leakage of over $100,000. He also implemented automated room selection and redundant-room cleanup, with reported improvements of 80% in manual effort and 30% in query performance respectively.

### How did he automate supplier data ingestion?
He used Microsoft Graph API to identify supplier emails and attachments, extract files and transfer supplier data into the mapping pipeline, saving approximately three manual days per month.

### What is his strongest backend experience?
His documented experience includes hotel and room mapping, supplier integration, booking validation, automation, hotel and room content APIs, OpenSearch search relevance, caching, event-driven audit pipelines and API integrations.
