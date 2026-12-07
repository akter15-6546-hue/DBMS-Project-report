# Performance Evaluation of Redis Caching Strategies with Relational Databases

**Course:** CSE-311 (Database Management System)  
**Institution:** Daffodil International University  
**Submitted By:** Neela Akter (ID: 222-15-6546)  
**Submitted To:** Md. Hasanuzzaman, Lecturer, Dept. of CSE  

## Overview
This project benchmarks three caching patterns—Cache-Aside (Lazy Loading), Write-Through, and Write-Behind (Write-Back)—using Redis 7 and PostgreSQL 15 under skewed Zipfian workload traffic ($\alpha = 1.35$, 85% reads / 15% writes across 50,000 catalog records).

## How to Run
1. Start PostgreSQL and Redis containers:
   `bash
   docker-compose up -d
2.pip install -r requirements.txt
3.python benchmark.py
