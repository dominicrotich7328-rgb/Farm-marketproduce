from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['buyer_name', 'buyer_email', 'buyer_address', 'quantity', 'notes']
        widgets = {
            'buyer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your name'}),
            'buyer_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'buyer_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Delivery address'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Add a note or delivery instruction (optional)'}),
        }


class PaymentForm(forms.Form):
    PAYMENT_METHODS = [
        ('card', 'Credit/Debit Card'),
        ('cod', 'Cash on Delivery'),
    ]

    buyer_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your name'}))
    buyer_email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}))
    buyer_address = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Delivery address'}))
    payment_method = forms.ChoiceField(choices=PAYMENT_METHODS, widget=forms.Select(attrs={'class': 'form-select'}))
    card_name = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Name on card'}))
    card_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '1234 5678 9012 3456'}))
    expiry = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MM/YY'}))
    cvc = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'CVC'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Order notes (optional)'}))

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get('payment_method')
        if method == 'card':
            card_name = cleaned.get('card_name')
            card_number = cleaned.get('card_number')
            expiry = cleaned.get('expiry')
            cvc = cleaned.get('cvc')
            if not card_name or not card_number or not expiry or not cvc:
                raise forms.ValidationError('Enter valid card details to complete payment.')
        return cleaned
