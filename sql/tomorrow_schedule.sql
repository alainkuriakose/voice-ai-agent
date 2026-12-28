-- Tomorrow's schedule by technician. dispatch = GO only when the visit is confirmed.
SELECT technician, slot, customer, appliance, problem, landmark, source, dispatch, reason
FROM final_schedule
WHERE visit_date = (now() AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY technician_id, slot;
