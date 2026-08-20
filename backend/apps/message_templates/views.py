from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from salon.tenancy import BusinessScopedMixin
from .models import MessageLog, MessageTemplate
from .serializers import CommunicationPreviewSerializer, CommunicationSendSerializer, MessageLogSerializer, MessageTemplateSerializer


class MessageTemplateViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = MessageTemplate.objects.all()
    serializer_class = MessageTemplateSerializer
    read_roles = ['owner', 'reception', 'professional']
    write_roles = ['owner']
    search_fields = ['kind', 'title', 'body']
    ordering_fields = ['kind', 'title']

    @action(detail=False, methods=['post'])
    def preview(self, request):
        self.require_business_role(['owner', 'reception', 'professional'])
        serializer = CommunicationPreviewSerializer(
            data=request.data,
            context={'business': self.get_business(), 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='simulate-send')
    def simulate_send(self, request):
        self.require_business_role(['owner', 'reception'])
        serializer = CommunicationSendSerializer(
            data=request.data,
            context={'business': self.get_business(), 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        log = serializer.save()
        return Response(MessageLogSerializer(log).data, status=status.HTTP_201_CREATED)


class MessageLogViewSet(BusinessScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = MessageLog.objects.select_related('client', 'appointment', 'template')
    serializer_class = MessageLogSerializer
    search_fields = ['client__name', 'recipient', 'subject', 'body']
    ordering_fields = ['created_at', 'channel', 'status']
