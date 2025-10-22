from django.test import TestCase
from rest_framework.exceptions import ValidationError
from django.contrib.auth.models import User
from testapp.models import *
from testapp.serializers import *
import django.utils.timezone

class SerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        self.user_profile = UserProfile.objects.create(user=self.user, address="123 Test St")
        self.product = Product.objects.create(name="Test Product", description="Test Description", price=10.00, stockLevel=100, category="Test", vendor=self.user_profile)
        self.discount_code = DiscountCode.objects.create(code="TESTCODE", type="percentage", value=10, expiryDate=django.utils.timezone.now() + django.utils.timezone.timedelta(days=1), isActive=True)
        self.shopping_cart = ShoppingCart.objects.create(user=self.user_profile)

    def test_user_serializer_valid_data(self):
        data = {'username': 'newuser', 'email': 'new@example.com', 'password': 'newpass'}
        serializer = UserSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user = serializer.save()
        self.assertEqual(user.username, 'newuser')
        self.assertTrue(user.check_password('newpass'))

    def test_user_serializer_invalid_data(self):
        data = {'username': '', 'email': 'invalid', 'password': ''}
        serializer = UserSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('username', serializer.errors)
        self.assertIn('email', serializer.errors)
        self.assertIn('password', serializer.errors)

    def test_userprofile_serializer_valid_data(self):
        user_data = {'username': 'profileuser', 'email': 'profile@example.com', 'password': 'profilepass'}
        data = {'user': user_data, 'address': '456 Profile St'}
        serializer = UserProfileSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        profile = serializer.save()
        self.assertEqual(profile.address, '456 Profile St')
        self.assertEqual(profile.user.username, 'profileuser')

    def test_userprofile_serializer_invalid_data(self):
        user_data = {'username': '', 'email': 'invalid', 'password': ''}
        data = {'user': user_data, 'address': ''}
        serializer = UserProfileSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('user', serializer.errors)

    def test_product_serializer_valid_data(self):
        data = {'name': 'Valid Product', 'description': 'Valid Description', 'price': 20.00, 'stockLevel': 200, 'category': 'Valid', 'vendor': self.user_profile.pk, 'imageUrls': 'http://example.com/image.jpg'}
        serializer = ProductSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        product = serializer.save()
        self.assertEqual(product.name, 'Valid Product')
        self.assertEqual(product.vendor, self.user_profile)

    def test_product_serializer_invalid_data(self):
        data = {'name': '', 'description': '', 'price': -1, 'stockLevel': -1, 'category': '', 'vendor': None}
        serializer = ProductSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('name', serializer.errors)
        self.assertIn('price', serializer.errors)
        self.assertIn('stockLevel', serializer.errors)
        self.assertIn('vendor', serializer.errors)

    def test_discountcode_serializer_valid_data(self):
        data = {'code': 'VALID', 'type': 'percentage', 'value': 5, 'expiryDate': django.utils.timezone.now() + django.utils.timezone.timedelta(days=1), 'isActive': True}
        serializer = DiscountCodeSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        discount = serializer.save()
        self.assertEqual(discount.code, 'VALID')

    def test_discountcode_serializer_invalid_data(self):
        data = {'code': '', 'type': '', 'value': -1, 'expiryDate': django.utils.timezone.now() - django.utils.timezone.timedelta(days=1), 'isActive': None}
        serializer = DiscountCodeSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('code', serializer.errors)
        self.assertIn('type', serializer.errors)
        self.assertIn('value', serializer.errors)

    def test_cartitem_serializer_valid_data(self):
        data = {'productId': self.product.pk, 'quantity': 3}
        serializer = CartItemSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        cart_item = serializer.save(cart=self.shopping_cart)
        self.assertEqual(cart_item.quantity, 3)
        self.assertEqual(cart_item.cart, self.shopping_cart)

    def test_cartitem_serializer_invalid_data(self):
        data = {'productId': 999, 'quantity': -1}
        serializer = CartItemSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('productId', serializer.errors)
        self.assertIn('quantity', serializer.errors)

    def test_shoppingcart_serializer_valid_data(self):
        data = {'user': self.user_profile.pk}
        serializer = ShoppingCartSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        cart = serializer.save()
        self.assertEqual(cart.user, self.user_profile)

    def test_shoppingcart_serializer_invalid_data(self):
        data = {'user': 999}
        serializer = ShoppingCartSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('user', serializer.errors)

    def test_order_serializer_valid_data(self):
        data = {'user': self.user_profile.pk, 'shippingAddress': 'Valid Shipping', 'billingAddress': 'Valid Billing', 'status': 'Pending'}
        serializer = OrderSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        order = serializer.save()
        self.assertEqual(order.user, self.user_profile)
        self.assertEqual(order.shippingAddress, 'Valid Shipping')

    def test_order_serializer_invalid_data(self):
        data = {'user': 999, 'shippingAddress': '', 'billingAddress': ''}
        serializer = OrderSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('user', serializer.errors)
        self.assertIn('shippingAddress', serializer.errors)
        self.assertIn('billingAddress', serializer.errors)

    def test_payment_serializer_valid_data(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        data = {'order': order.pk, 'user': self.user_profile.pk, 'amount': 100, 'paymentGateway': 'Stripe'}
        serializer = PaymentSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        payment = serializer.save()
        self.assertEqual(payment.order, order)
        self.assertEqual(payment.user, self.user_profile)

    def test_payment_serializer_invalid_data(self):
        data = {'order': 999, 'user': 999, 'amount': -1, 'paymentGateway': ''}
        serializer = PaymentSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('order', serializer.errors)
        self.assertIn('user', serializer.errors)
        self.assertIn('amount', serializer.errors)
        self.assertIn('paymentGateway', serializer.errors)

    def test_review_serializer_valid_data(self):
        data = {'user': self.user_profile.pk, 'product': self.product.pk, 'rating': 5, 'comment': 'Valid Comment'}
        serializer = ReviewSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        review = serializer.save()
        self.assertEqual(review.user, self.user_profile)
        self.assertEqual(review.product, self.product)
        self.assertEqual(review.rating, 5)

    def test_review_serializer_invalid_data(self):
        data = {'user': 999, 'product': 999, 'rating': 0, 'comment': ''}
        serializer = ReviewSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('user', serializer.errors)
        self.assertIn('product', serializer.errors)
        self.assertIn('rating', serializer.errors)