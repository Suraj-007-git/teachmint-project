from rest_framework import serializers
from .models import Event, Booking

class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['id', 'name', 'total_tickets', 'available_tickets']
        read_only_fields = ['available_tickets'] # Available tickets set by logic, initially equal to total

class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ['id', 'event', 'user_id', 'quantity', 'status', 'created_at']
        read_only_fields = ['status', 'created_at']
