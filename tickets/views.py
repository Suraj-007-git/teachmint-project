from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Sum
from rest_framework import status, views
from rest_framework.response import Response
from .models import Event, Booking
from .serializers import EventSerializer, BookingSerializer

class InitializeEventView(views.APIView):
    def post(self, request):
        serializer = EventSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(available_tickets=serializer.validated_data['total_tickets'])
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BookTicketView(views.APIView):
    def post(self, request):
        event_id = request.data.get('event')
        user_id = request.data.get('user_id')
        quantity = request.data.get('quantity')

        if not all([event_id, user_id, quantity]):
             return Response({"error": "Missing required fields"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                 return Response({"error": "Quantity must be positive"}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError:
             return Response({"error": "Invalid quantity"}, status=status.HTTP_400_BAD_REQUEST)

        # Constraint: User cannot book more than 2 tickets for the same event
        # We check this outside the lock first for quick rejection, but strictly should be inside or just rely on the lock if we want absolute consistency.
        # However, checking existing bookings doesn't require locking the Event, but might require locking the Booking table if we want to be 100% sure no other booking is happening for this user.
        # Given the requirement is about "race condition where multiple users try to book the last seat", the critical resource is the Event seat count.
        # We will check the user limit inside the transaction to be safe.

        try:
            with transaction.atomic():
                # Lock the event row
                event = Event.objects.select_for_update().get(pk=event_id)

                # Check user limit
                current_bookings = Booking.objects.filter(event=event, user_id=user_id, status='active').aggregate(sum_quantity=Sum('quantity'))['sum_quantity'] or 0
                if current_bookings + quantity > 2:
                    return Response({"error": "Cannot book more than 2 tickets for this event"}, status=status.HTTP_400_BAD_REQUEST)

                # Check availability
                if event.available_tickets < quantity:
                    return Response({"error": "Not enough tickets available"}, status=status.HTTP_400_BAD_REQUEST)

                # Book tickets
                event.available_tickets -= quantity
                event.save()

                booking = Booking.objects.create(event=event, user_id=user_id, quantity=quantity)
                
                serializer = BookingSerializer(booking)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Event.DoesNotExist:
            return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CancelTicketView(views.APIView):
    def post(self, request, pk):
        # pk is the booking ID
        try:
            with transaction.atomic():
                booking = Booking.objects.select_for_update().get(pk=pk)
                
                if booking.status == 'cancelled':
                    return Response({"error": "Booking already cancelled"}, status=status.HTTP_400_BAD_REQUEST)

                event = Event.objects.select_for_update().get(pk=booking.event.id)

                # Return tickets
                event.available_tickets += booking.quantity
                event.save()

                booking.status = 'cancelled'
                booking.save()

                return Response({"message": "Booking cancelled successfully"}, status=status.HTTP_200_OK)

        except Booking.DoesNotExist:
            return Response({"error": "Booking not found"}, status=status.HTTP_404_NOT_FOUND)
