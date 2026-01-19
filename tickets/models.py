from django.db import models

class Event(models.Model):
    name = models.CharField(max_length=255, unique=True)
    total_tickets = models.PositiveIntegerField()
    available_tickets = models.PositiveIntegerField()

    def __str__(self):
        return self.name

class Booking(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('cancelled', 'Cancelled'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='bookings')
    user_id = models.CharField(max_length=255) # Assuming simple string ID
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user_id} - {self.event.name} ({self.quantity})"
