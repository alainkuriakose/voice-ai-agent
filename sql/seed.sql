-- Mock data only. All names, numbers and addresses are invented.
INSERT INTO technicians VALUES (1, 'Ravi'), (2, 'Imran'), (3, 'Sunita');

INSERT INTO customers (id, name, phone, language, address) VALUES
 (1,  'Asha Verma',    '+910000000001', 'en', '12 Lake Road'),
 (2,  'Bharat Shah',   '+910000000002', 'en', '4 Park Street'),
 (3,  'Charu Nair',    '+910000000003', 'en', '88 Hill View'),
 (4,  'Deepak Rao',    '+910000000004', 'en', '23 Temple Lane'),
 (5,  'Esha Gupta',    '+910000000005', 'en', '7 Station Road'),
 (6,  'Farhan Ali',    '+910000000006', 'en', '51 Garden Colony'),
 (7,  'Gita Menon',    '+910000000007', 'en', '9 College Road'),
 (8,  'Harish Jain',   '+910000000008', 'en', '30 Market Street'),
 (9,  'Isha Kapoor',   '+910000000009', 'en', '16 River Side'),
 (10, 'Jatin Yadav',   '+910000000010', 'hi', '2 Gandhi Nagar'),
 (11, 'Kavita Joshi',  '+910000000011', 'hi', '64 Sector 5'),
 (12, 'Lalit Mehta',   '+910000000012', 'en', '19 Old Town'),
 (13, 'Meera Pillai',  '+910000000013', 'en', '73 Beach Road'),
 (14, 'Naveen Kumar',  '+910000000014', 'hi', '5 Civil Lines');

-- 10 visits in 12 possible places. 09-11 and 11-13 are full.
INSERT INTO visits (id, customer_id, technician_id, visit_date, slot, appliance) VALUES
 (1,  1,  1, %(tomorrow)s, '09-11', 'refrigerator'),
 (2,  2,  2, %(tomorrow)s, '09-11', 'air conditioner'),
 (3,  3,  1, %(tomorrow)s, '14-16', 'microwave'),
 (4,  4,  3, %(tomorrow)s, '09-11', 'water purifier'),
 (5,  5,  2, %(tomorrow)s, '16-18', 'washing machine'),
 (6,  6,  1, %(tomorrow)s, '11-13', 'geyser'),
 (7,  7,  2, %(tomorrow)s, '11-13', 'washing machine'),
 (8,  8,  3, %(tomorrow)s, '11-13', 'television'),
 (9,  9,  2, %(tomorrow)s, '14-16', 'refrigerator'),
 (10, 10, 1, %(tomorrow)s, '16-18', 'refrigerator');
SELECT setval(pg_get_serial_sequence('visits', 'id'), 100);

-- These customers said in advance which of tomorrow's slots they accept.
INSERT INTO waiting_list (id, customer_id, appliance, problem, preferred_slots, priority, joined_at) VALUES
 (1, 11, 'refrigerator',    'not cooling', '{14-16,16-18}', 1, now() - interval '1 day'),
 (2, 12, 'air conditioner', 'water leak',  '{14-16}',       2, now() - interval '3 days'),
 (3, 13, 'washing machine', 'not spinning','{16-18}',       2, now() - interval '2 days'),
 (4, 14, 'geyser',          'no hot water','{09-11}',       2, now() - interval '4 days');
