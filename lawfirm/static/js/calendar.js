document.addEventListener('DOMContentLoaded', function() {
    // Initialize FullCalendar only if the element exists
    const calendarEl = document.getElementById('consultation-calendar');
    if (calendarEl) {
        const calendar = new FullCalendar.Calendar(calendarEl, {
            initialView: 'dayGridMonth',
            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek'
            },
            events: '/api/calendar-events/',
            eventColor: '#29AB87',
            eventTextColor: 'white',
            dayMaxEventRows: 3,
            eventDisplay: 'block',
            height: 'auto',
            datesSet: function(info) {
                // Load events for the visible date range
                const start = info.view.currentStart.toISOString().split('T')[0];
                const end = info.view.currentEnd.toISOString().split('T')[0];
                calendar.refetchEvents();
            },
            eventClick: function(info) {
                alert('Appointment: ' + info.event.title + 
                      '\nTime: ' + info.event.start.toLocaleTimeString() +
                      '\nStatus: ' + info.event.extendedProps.status);
            }
        });
        calendar.render();
    }
    
    // Handle available times dropdown when date changes
    const dateInput = document.getElementById('id_date');
    const timeInput = document.getElementById('id_time');
    
    if (dateInput && timeInput) {
        dateInput.addEventListener('change', function() {
            const selectedDate = this.value;
            if (selectedDate) {
                fetch(`/api/available-times/?date=${selectedDate}`)
                .then(response => response.json())
                .then(data => {
                    // Clear current options
                    timeInput.innerHTML = '<option value="">Select a time</option>';
                    
                    // Add available times
                    if (data.available_times && data.available_times.length > 0) {
                        data.available_times.forEach(time => {
                            const option = document.createElement('option');
                            option.value = time;
                            option.textContent = formatTime(time);
                            timeInput.appendChild(option);
                        });
                    } else {
                        const option = document.createElement('option');
                        option.value = '';
                        option.textContent = 'No available slots - try another date';
                        option.disabled = true;
                        timeInput.appendChild(option);
                    }
                })
                .catch(error => {
                    console.error('Error fetching available times:', error);
                    timeInput.innerHTML = '<option value="">Error loading times</option>';
                });
            }
        });
    }
    
    // Format time for display (24hr to 12hr)
    function formatTime(time24) {
        const [hours, minutes] = time24.split(':');
        let hours12 = parseInt(hours);
        const ampm = hours12 >= 12 ? 'PM' : 'AM';
        hours12 = hours12 % 12;
        hours12 = hours12 ? hours12 : 12; // Convert 0 to 12
        return `${hours12}:${minutes} ${ampm}`;
    }
    
    // Open calendar modal from consultation page
    const openCalendarBtn = document.querySelector('[data-bs-target="#calendarModal"]');
    if (openCalendarBtn) {
        openCalendarBtn.addEventListener('click', function() {
            // Calendar is already initialized in the modal
        });
    }
});