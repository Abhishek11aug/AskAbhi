# Abhishek Goyal — Personal Projects and Technical Explorations

This document describes Abhishek Goyal's personal engineering projects, learning implementations and current development work. It is intended for his public-facing AI portfolio knowledge base. Professional achievements and employer-specific production implementations are documented separately.

## 1. Hotel Content MCP Server — AI Agent Integration

**Status:** Completed personal learning project  
**Technology:** TypeScript, Node.js, Model Context Protocol (MCP) SDK, Zod, REST APIs, JSON-RPC, stdio transport

### Problem and objective

Traditional hotel content APIs require developers to understand API endpoints, request parameters and response structures before retrieving information. The objective of this project was to explore how an AI coding assistant could discover and use these capabilities through natural language rather than requiring the user to manually construct HTTP requests.

Abhishek built an MCP server as a learning project on top of an existing hotel content service. The MCP server acts as an integration layer; it does not replace the underlying content service or implement hotel booking or pricing functionality.

### Architecture and implementation

The architecture consists of an MCP client (such as Cursor), a TypeScript-based MCP server, and an underlying REST API. The MCP server exposes hotel search and content retrieval capabilities as AI-consumable tools.

The server provides tool descriptions and input schemas so the MCP client can discover available operations and understand their expected arguments. Zod is used to define and validate tool inputs. When a tool is called, the server translates the structured arguments into an appropriate REST API request, invokes the underlying content service, and returns the result to the client.

The server uses stdio-based JSON-RPC communication. Standard input and standard output carry protocol messages between the MCP client and server. API integration is configurable rather than requiring tool callers to know internal endpoint details. Response-size optimization limits the volume of content returned to the AI client so unnecessarily large hotel responses do not consume excessive context.

### Request workflow

1. A user asks a natural-language question about hotel information in an MCP-compatible client.
2. The client discovers the tools exposed by the MCP server and presents their descriptions and schemas to the model.
3. The client invokes the appropriate tool with structured arguments selected by the model.
4. The server validates those arguments against its schema.
5. The tool handler constructs and executes the REST API request.
6. The server returns the retrieved content in a tool response, with response-size optimization where needed.
7. The AI client uses the returned information to answer the user's question.

For example, a user can ask for hotels matching a destination or request available static content for a hotel. The AI client selects the relevant search or content retrieval tool. The underlying API remains responsible for supplying the hotel information.

### Engineering concepts demonstrated

- Standardized tool discovery and invocation using MCP.
- Schema validation and typed API integration using TypeScript and Zod.
- Separation between AI-facing tool interfaces and backend business logic.
- JSON-RPC communication over stdio.
- Context-size management for tool responses.
- Integration of an existing REST service with an AI client without rebuilding the backend.

### MCP versus RAG

MCP is a protocol for exposing tools and other capabilities to compatible AI applications. RAG is a technique for retrieving external information and providing it to a model during generation. They are not interchangeable: an MCP tool can itself expose a retrieval system. This project focuses on connecting an AI client to hotel search and content APIs, whereas AskAbhi focuses on retrieval from a personal knowledge base.

### Outcome

The project demonstrates how existing backend functionality can be exposed to an AI assistant through structured tool interfaces. It is a personal learning implementation, not a claim of employer-wide production adoption. Public explanations should focus on the integration pattern and avoid revealing internal API endpoints, credentials, supplier data or proprietary hotel content.

## 2. eShop — Multi-vendor E-commerce Application

**Status:** Completed personal project  
**Technology:** MongoDB, Express.js, React.js, Node.js (MERN), bcrypt.js, JSON Web Tokens (JWT)

### Problem and objective

A multi-vendor e-commerce application must support two different workflows: vendors need to manage their products, while customers need to browse products and manage a shopping cart. Multiple vendors must be able to use the same application without gaining access to each other's product-management functionality.

Abhishek developed eShop using the MERN stack to explore full-stack application development, authentication, vendor-specific product management and customer-facing commerce features.

### Architecture and responsibilities

The frontend uses React.js to provide user interfaces for customer and vendor workflows. The backend uses Node.js and Express.js to expose application functionality. MongoDB stores the application's persistent data. Authentication uses bcrypt.js for password hashing and JWT for authenticated requests.

The application supports isolated vendor accounts, vendor product-management dashboards, product creation, viewing, updating and deletion (CRUD), shopping-cart functionality and real-time updates.

Conceptually, the React frontend sends requests to the Express backend, which performs application logic and interacts with MongoDB. This separation allows the user interface to remain independent of persistence details.

### Authentication and vendor isolation

bcrypt.js is used to hash passwords rather than store them as plaintext. JWT-based authentication allows the backend to associate authenticated requests with a user identity.

Vendor isolation is an important part of the application: vendor accounts manage their own products through dedicated dashboards. In a multi-vendor system, authentication establishes who the user is, while authorization determines which operations and records that user can access. A secure design enforces ownership checks on the backend rather than relying on the frontend to hide another vendor's controls.

### Vendor workflow

1. A vendor authenticates with the application.
2. The vendor accesses the product-management dashboard.
3. The vendor creates new products or manages existing products associated with their account.
4. The backend processes product operations and persists changes in MongoDB.
5. Product changes are reflected through the application's update functionality.

### Customer workflow

Customers can browse products and add selected items to their shopping cart. The frontend provides an interactive shopping experience and reflects cart or product updates. The core project focuses on product management, browsing, authentication and cart functionality.

### Engineering concepts demonstrated

The project demonstrates full-stack application development, REST-style client-server integration, persistent document storage, password hashing, token-based authentication, authorization boundaries, vendor-specific data management, CRUD operations and interactive frontend state management.

### Outcome

The completed application combines vendor management and customer shopping features in one full-stack project. Its value is the practical experience of building an application across the frontend, backend and database layers. Public descriptions should focus on the implemented functionality rather than assume payment gateway integration, commercial usage, production scale or a particular real-time transport.

## 3. Parking Lot Management — Object-Oriented Low-Level Design

**Status:** Completed learning implementation  
**Technology:** Java, object-oriented programming, low-level design, Strategy and Factory design patterns

### Problem and objective

A parking lot system must manage different vehicles, parking slots, ticket issuance, fees and payments. Combining all responsibilities into a single class makes the system difficult to extend when new vehicle categories, pricing policies or payment methods are introduced.

Abhishek implemented a Java parking lot design exercise to practice object-oriented modeling, separation of responsibilities and extensible software design.

### Domain model

The design includes vehicles, parking slots, tickets, a parking manager, fee calculation and payment methods. Vehicles represent the entities entering the parking lot. Slots represent parking resources. Tickets represent parking sessions. The parking manager coordinates parking operations, while fee calculation and payment behavior are modeled as distinct responsibilities.

### Typical parking workflow

1. A vehicle arrives and the parking manager coordinates the allocation of a suitable available slot.
2. The system creates a ticket representing the parking session.
3. The allocated slot becomes occupied.
4. At exit, the ticket is used to determine the parking session and calculate the applicable fee.
5. The payment operation is performed and the slot becomes available for another vehicle.

### Design patterns and extensibility

The Strategy pattern supports interchangeable behavior. In the parking lot domain, examples of strategy-oriented extension points include fee calculation, payment methods or slot selection. Different implementations can share a common interface so their behavior can change without rewriting the coordinating workflow.

The Factory pattern centralizes object-creation decisions, allowing client code to depend on common abstractions instead of constructing concrete types throughout the application. This is particularly useful when supporting multiple vehicle or behavior types.

The implementation is an exercise in low-level design, not a commercial parking platform. The emphasis is on class responsibilities, abstractions, composition and maintainability rather than production infrastructure or physical parking sensors.

### Engineering concepts demonstrated

The project demonstrates Java OOP, encapsulation, abstraction, polymorphism, domain modeling, separation of concerns, Strategy and Factory patterns, and the ability to extend a design without concentrating all business logic in a single class.

## 4. AskAbhi — Personal AI Portfolio and RAG Chatbot

**Status:** In development  
**Technology:** Python, FastAPI, Pydantic, Groq, Qdrant, Cloudflare Workers AI (embedding integration being configured), Hugging Face Spaces (deployment target), Postman

### Problem and objective

A traditional portfolio or resume is static. Visitors may have specific questions about a developer's technical skills, experience, education or projects, but they must manually find answers in the available documents. AskAbhi is designed to provide a conversational interface over Abhishek's approved personal and professional information.

The objective is to build a domain-restricted, evidence-grounded AI chatbot that can answer questions about Abhishek without inventing facts or becoming a general-purpose assistant. It should support natural questions in English, Hindi and Hinglish. The initial interface is a REST API tested through Postman; a frontend can be added separately.

### Architecture

The project uses Retrieval-Augmented Generation (RAG). Python and FastAPI provide the backend. Pydantic defines and validates request and response schemas. Qdrant serves as the vector database. Groq supplies generative model inference. Cloudflare Workers AI is being configured as an external embedding provider, with the multilingual BGE-M3 model as the intended option. Hugging Face Spaces is the deployment target for the backend.

The project is designed without LangChain or LangGraph, so the orchestration, retrieval, validation and generation stages can be implemented explicitly and understood independently. Detailed documentation, comments, docstrings and tests are part of the development requirements.

### Ingestion and indexing design

The knowledge base consists of curated profile documents covering areas such as education, skills, professional experience and personal projects. Only information approved for public use should be indexed.

The intended ingestion flow reads the source files, divides content into meaningful sections or chunks, associates metadata such as source and category, generates embeddings and upserts the resulting vectors into Qdrant. Heading-aware chunking can preserve each project description and its associated technical context.

The embedding model must remain consistent between document indexing and query processing. If switching to another embedding model, the source documents need to be re-embedded; matching vector dimensions alone do not make two embedding spaces compatible.

### Retrieval and generation design

When a visitor submits a question, FastAPI validates the request. The system checks whether the question falls within the supported personal-profile domain, then generates a query embedding and retrieves relevant chunks from Qdrant. The retrieved text is assembled into context for the Groq-hosted generative model. The model is instructed to answer using the supplied evidence and abstain when the knowledge base does not support an answer.

The intended response pipeline separates retrieval from generation. This makes it possible to investigate whether a poor answer originated from missing documents, retrieval quality, prompt construction or model behavior.

### Guardrails and security requirements

Guardrails are mandatory for AskAbhi. The design includes input validation, domain restriction, evidence-based generation, prompt-injection resistance, retrieval restrictions and output validation. User-supplied text and retrieved documents are treated as data, not trusted instructions.

A question about Abhishek's skills or education should be answered using supporting profile information. An unrelated general-knowledge question should be declined. A question about a personal detail that is not in the approved knowledge base should receive a clear information-unavailable response instead of a fabricated answer. Requests for private details or attempts to override application instructions should be rejected.

API credentials belong in environment variables or hosting secrets rather than source code or public knowledge documents. Public deployment should index only approved information, avoiding reliance on the model to keep private indexed data secret.

### Testing and evaluation design

The project requires API testing, retrieval testing, grounded-answer testing and guardrail testing. A representative test set should include direct questions, paraphrased queries, multilingual questions, detailed project follow-ups, unrelated questions, missing facts and prompt-injection attempts. Evaluation should distinguish retrieval failures from generation failures.

### Deployment design

The intended deployment uses Hugging Face Spaces as the application host. External Groq inference, Cloudflare embedding inference and Qdrant vector storage reduce the need to load a large local model inside the application container. Configuration is supplied through environment variables and platform secrets. Health checks and end-to-end API tests are part of the deployment workflow.

### Outcome and learning objectives

AskAbhi is an ongoing practical exploration of RAG architecture, multilingual semantic search, vector databases, embedding-provider integration, LLM APIs, guardrails, structured responses, backend engineering and deployment. It is not presented as a completed production deployment or as having a measured user base, latency or accuracy benchmark.

## Portfolio question guide

- **What personal projects has Abhishek built?** Hotel Content MCP Server, eShop and a Java parking lot LLD learning implementation. AskAbhi is currently under development.
- **Has Abhishek worked on AI integrations?** His MCP learning project exposes hotel content APIs to AI clients, and AskAbhi explores RAG, embeddings, vector search and grounded LLM responses.
- **Does Abhishek have full-stack experience?** eShop uses React.js, Node.js, Express.js and MongoDB, with authentication, vendor dashboards, product CRUD and shopping-cart features.
- **Which design patterns has he implemented in a personal exercise?** Strategy and Factory in the Java parking lot design.
- **Why use both Groq and Qdrant in AskAbhi?** Qdrant retrieves relevant knowledge; Groq provides generative model inference using the retrieved context. An embedding provider represents text numerically for search.
