# Domain Model

Version: 1.0

Status: Approved

Owner: EduNova Team

Last Updated: 2026-07-22

---

# Purpose

This document defines the domain model of EduNova ERP.

The domain model describes the business structure of the platform.

It is independent of:

- Database implementation
- APIs
- Programming language
- Framework

The Domain Model is the reference for all technical decisions.

---

# Core Philosophy

EduNova is organized around Business Domains.

Every domain owns its own data, services, workflows and business rules.

Domains communicate through Business Events.

No domain accesses another domain's database directly.

---

# System Overview

                        EduNova ERP

                              │

        ┌─────────────────────┼─────────────────────┐

        ▼                     ▼                     ▼

   Shared Kernel         Business Domains      Core Engines

---

# Shared Kernel

The Shared Kernel contains reusable technical components.

Shared contains no business logic.

Shared includes

- Base Model
- Base Repository
- Base Service
- Unit Of Work
- Exceptions
- Utilities
- Security
- Pagination
- Audit
- Multi Tenant Support

---

# Business Domains

EduNova is divided into independent domains.

Identity

Schools

Academics

Students

Teachers

Finance

Communication

Reporting

Workflow

Timeline

Notification

Documents

---

# Domain Relationships

Identity

↓

Schools

↓

Academics

↓

Enrollments

↓

Finance

↓

Reporting

Communication is available to every domain.

Workflow is available to every domain.

Timeline is available to every domain.

Notification is available to every domain.

---

# Academic Domain

The Academic Domain manages learning.

It contains

Subjects

Programs

Levels

Groups

Sessions

Attendance

Evaluations

Certificates

Academic Rules

---

# Student Domain

The Student Domain manages people.

It contains

Student Profile

Parents

Emergency Contacts

Documents

Medical Information

Student History

Student Status

The Student Domain never stores attendance or payments.

---

# Enrollment Domain

Enrollment is the heart of EduNova.

Enrollment connects

Student

↓

Subject

↓

Program

↓

Level

↓

Group

↓

Financial Contract

↓

Teacher Assignment

↓

Timeline

↓

Workflow

Enrollment owns

Progress

Attendance

Evaluations

Financial Contract

Group Membership

Teacher Assignment

Learning History

---

# Teacher Domain

Teacher manages

Teacher Profile

Qualifications

Availability

Contracts

Assignments

Performance

Payroll Integration

Teaching responsibility belongs to Teacher Assignment.

---

# Finance Domain

Finance manages

Financial Contracts

Payment Plans

Invoices

Payments

Refunds

Discounts

Scholarships

Accounting Integration

Finance never manages students directly.

Finance always works through Enrollment.

---

# Communication Domain

Communication manages

SMS

Email

WhatsApp

Push Notifications

Templates

Campaigns

Logs

---

# Reporting Domain

Reporting manages

Academic Reports

Financial Reports

Operational Reports

Dashboards

KPIs

Exports

---

# Core Engines

The platform provides reusable engines.

Workflow Engine

Event Engine

Timeline Engine

Notification Engine

Document Engine

Rule Engine

Scheduling Engine

Assignment Engine

Each engine can be used by every business domain.

---

# Aggregate Roots

The following entities are Aggregate Roots.

School

Student

Enrollment

Teacher

Financial Contract

Group

Every Aggregate Root protects its own consistency.

---

# Domain Communication

Domains never call each other's repositories.

Instead

Business Action

↓

Business Event

↓

Subscribers

↓

Other Domains

Example

Student Registered

↓

Enrollment Domain

↓

Financial Domain

↓

Timeline

↓

Notifications

---

# Transaction Boundary

One Business Operation

↓

One Transaction

Examples

Student Registration

Enrollment

Payment Reception

Teacher Replacement

Promotion

Group Transfer

Each operation is atomic.

---

# Business Engines

Academic Engine

Responsible for learning.

Financial Engine

Responsible for commercial operations.

Assignment Engine

Responsible for temporal assignments.

Scheduling Engine

Responsible for sessions.

Workflow Engine

Responsible for business processes.

Timeline Engine

Responsible for history.

Notification Engine

Responsible for communication.

Rule Engine

Responsible for configurable policies.

Document Engine

Responsible for document generation.

---

# Ownership Rules

Student owns

Personal Information

Enrollment owns

Learning Journey

Financial Contract owns

Commercial Agreement

Teacher Assignment owns

Teaching Responsibility

Group owns

Teaching Schedule

Session owns

Attendance Records

Invoice owns

Payments

---

# Business Language

The platform uses Business Operations instead of CRUD.

Examples

Register Student

Enroll Student

Assign Teacher

Replace Teacher

Transfer Group

Receive Payment

Promote Student

Pause Enrollment

Resume Enrollment

Graduate Student

Generate Certificate

Business language is used in

Services

Events

Workflow

Documentation

APIs

---

# Architecture Principles

Business First

API First

Domain Driven Design

Event Driven Architecture

Workflow Driven

Multi Tenant

Auditability

Scalability

Extensibility

Testability

---

# Future Domains

CRM

HR

Library

Inventory

Transportation

Dormitory

Examinations

Learning Management System

AI Assistant

Marketplace

Public API

---

# Conclusion

EduNova is not designed around database tables.

EduNova is designed around Business Domains and Business Processes.

Database tables are implementation details.

Business operations are the core of the platform.