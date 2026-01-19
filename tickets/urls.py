from django.urls import path
from .views import InitializeEventView, BookTicketView, CancelTicketView

urlpatterns = [
    path('events/', InitializeEventView.as_view(), name='initialize-event'),
    path('bookings/', BookTicketView.as_view(), name='book-ticket'),
    path('bookings/<int:pk>/cancel/', CancelTicketView.as_view(), name='cancel-ticket'),
]
