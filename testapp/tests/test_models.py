from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
import django.utils.timezone
from testapp.models import *
from decimal import Decimal

class ModelTests(TestCase):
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

    def test_userprofile_str(self):
        self.assertEqual(str(self.user_profile), self.user.username)

    def test_product_str(self):
        self.assertEqual(str(self.product), "Test Product")

    def test_product_update_stock(self):
        self.product.update_stock(-10)
        self.assertEqual(self.product.stockLevel, 90)
        self.product.update_stock(20)
        self.assertEqual(self.product.stockLevel, 110)

    def test_discountcode_str(self):
        self.assertEqual(str(self.discount_code), "TESTCODE")

    def test_discountcode_validate(self):
        self.assertTrue(self.discount_code.validate(100))
        self.discount_code.expiryDate = django.utils.timezone.now() - django.utils.timezone.timedelta(days=1)
        self.discount_code.save()
        self.assertFalse(self.discount_code.validate(100))
        self.discount_code.isActive = False
        self.discount_code.save()
        self.assertFalse(self.discount_code.validate(100))

    def test_shoppingcart_calculate_total(self):
        CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        total = self.shopping_cart.calculate_total()
        self.assertEqual(total, Decimal('20.00'))

    def test_shoppingcart_apply_discount(self):
        self.shopping_cart.apply_discount("TESTCODE")
        self.assertEqual(self.shopping_cart.discountCode, self.discount_code)
        self.shopping_cart.apply_discount("NONEXISTENT")
        self.assertEqual(self.shopping_cart.discountCode, self.discount_code) # Should remain unchanged

    def test_shoppingcart_clear_cart(self):
        CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        self.shopping_cart.discountCode = self.discount_code
        self.shopping_cart.clear_cart()
        self.assertEqual(self.shopping_cart.cartitem_set.count(), 0)
        self.assertIsNone(self.shopping_cart.discountCode)

    def test_shoppingcart_total_amount_property(self):
        CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        self.shopping_cart.discountCode = self.discount_code
        self.shopping_cart.save()
        total = self.shopping_cart.total_amount
        self.assertEqual(total, Decimal('18.00'))

        self.discount_code.type = 'fixed'
        self.discount_code.value = 5
        self.discount_code.save()
        total = self.shopping_cart.total_amount
        self.assertEqual(total, Decimal('15.00'))

    def test_cartitem_str(self):
        cart_item = CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        self.assertEqual(str(cart_item), f"2 x Test Product in Cart {self.shopping_cart.cartId}")

    def test_cartitem_save_sets_unitprice(self):
        cart_item = CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        self.assertEqual(cart_item.unitPrice, self.product.price)

    def test_order_total_amount_property(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        OrderItem.objects.create(order=order, product=self.product, quantity=3)
        self.assertEqual(order.total_amount, Decimal('30.00'))

    def test_order_update_status(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        order.update_status("Shipped")
        self.assertEqual(order.status, "Shipped")

    def test_order_get_items(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        OrderItem.objects.create(order=order, product=self.product, quantity=3)
        items = order.get_items()
        self.assertEqual(len(items), 1)

    def test_orderitem_save_sets_unitprice(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        order_item = OrderItem.objects.create(order=order, product=self.product, quantity=3)
        self.assertEqual(order_item.unitPrice, self.product.price)

    def test_payment_process_payment(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        payment = Payment.objects.create(order=order, user=self.user_profile, amount=100, paymentGateway="Test Gateway")
        payment.process_payment({})
        self.assertIsNotNone(payment.transactionId)
        self.assertEqual(payment.status, "Completed")

    def test_review_submit(self):
        review = Review.objects.create(user=self.user_profile, product=self.product, rating=5, comment="Test Comment")
        review.submit()
        self.assertEqual(review.status, "Submitted")

    def test_review_moderate(self):
        review = Review.objects.create(user=self.user_profile, product=self.product, rating=5, comment="Test Comment")
        review.moderate("approve")
        self.assertEqual(review.status, "approve")
        review.moderate("reject")
        self.assertEqual(review.status, "reject")