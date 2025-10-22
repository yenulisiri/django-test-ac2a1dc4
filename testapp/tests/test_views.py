from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth.models import User
from testapp.models import *
from django.utils import timezone
from rest_framework.authtoken.models import Token
import json

class ViewTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )

        self.user_profile = UserProfile.objects.create(user=self.user, address="123 Test St")
        self.user_profile2 = UserProfile.objects.create(user=self.user2, address="123 Test St")
        self.product = Product.objects.create(name="Test Product", description="Test Description", price=10.00, stockLevel=100, category="Test", vendor=self.user_profile)
        self.discount_code = DiscountCode.objects.create(code="TESTCODE", type="percentage", value=10, expiryDate=timezone.now() + timezone.timedelta(days=1), isActive=True)
        self.shopping_cart = ShoppingCart.objects.create(user=self.user_profile)

        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )

        self.token = Token.objects.create(user=self.user)
        self.admin_token = Token.objects.create(user=self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_user_registration(self):
        url = reverse('register')
        data = {'username': 'newuser', 'email': 'new@example.com', 'password': 'newpass'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(UserProfile.objects.count(), 3)

    def test_user_profile_get(self):
        url = reverse('profile')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], "123 Test St")

    def test_user_profile_put(self):
        url = reverse('profile')
        data = {'user': {'username': 'updateduser', 'email': 'updated@example.com'}, 'address': '456 Updated St'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['address'], '456 Updated St')
        self.assertEqual(User.objects.get(username='updateduser').email, 'updated@example.com')

    def test_product_list_get(self):
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_product_detail_get(self):
        url = reverse('product-detail', args=[self.product.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Test Product")

    def test_product_create_post(self):
        url = reverse('product-create')
        self.user_profile.vendor_products.set([self.product]) # Ensure vendor rights
        data = {'name': 'New Product', 'description': 'New Description', 'price': 20.00, 'stockLevel': 200, 'category': 'New', 'vendor': self.user_profile.pk}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 2)

    def test_product_create_post_unauthorized(self):
        url = reverse('product-create')
        data = {'name': 'New Product', 'description': 'New Description', 'price': 20.00, 'stockLevel': 200, 'category': 'New', 'vendor': self.user_profile.pk}
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=self.user2).key)
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Product.objects.count(), 1)

    def test_product_update_put(self):
        self.user_profile.vendor_products.set([self.product])  # Ensure vendor rights
        url = reverse('product-update', args=[self.product.pk])
        data = {'name': 'Updated Product', 'description': 'Updated Description', 'price': 25.00, 'stockLevel': 250, 'category': 'Updated', 'vendor': self.user_profile.pk}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Product.objects.get(pk=self.product.pk).name, "Updated Product")

    def test_product_update_put_unauthorized(self):
        url = reverse('product-update', args=[self.product.pk])
        data = {'name': 'Updated Product', 'description': 'Updated Description', 'price': 25.00, 'stockLevel': 250, 'category': 'Updated', 'vendor': self.user_profile.pk}
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=self.user2).key)
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Product.objects.get(pk=self.product.pk).name, "Test Product")

    def test_product_delete(self):
        self.user_profile.vendor_products.set([self.product]) # Ensure vendor rights
        url = reverse('product-delete', args=[self.product.pk])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Product.objects.count(), 0)

    def test_product_delete_unauthorized(self):
        url = reverse('product-delete', args=[self.product.pk])
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=self.user2).key)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Product.objects.count(), 1)

    def test_discount_code_list_get(self):
        url = reverse('discount-code-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_discount_code_create_post(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.admin_token.key)
        url = reverse('discount-code-create')
        data = {'code': 'NEWCODE', 'type': 'fixed', 'value': 5, 'expiryDate': timezone.now() + timezone.timedelta(days=1), 'isActive': True}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DiscountCode.objects.count(), 2)

    def test_discount_code_create_post_unauthorized(self):
        url = reverse('discount-code-create')
        data = {'code': 'NEWCODE', 'type': 'fixed', 'value': 5, 'expiryDate': timezone.now() + timezone.timedelta(days=1), 'isActive': True}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(DiscountCode.objects.count(), 1)

    def test_shopping_cart_get(self):
        url = reverse('shopping-cart')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user'], self.user_profile.pk)

    def test_cart_item_add_post(self):
        url = reverse('cart-item-add')
        data = {'productId': self.product.pk, 'quantity': 2}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CartItem.objects.count(), 1)
        self.assertEqual(CartItem.objects.first().quantity, 2)

    def test_cart_item_delete(self):
        cart_item = CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        url = reverse('cart-item-delete', args=[cart_item.pk])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_apply_discount_code_post(self):
        url = reverse('apply-discount')
        data = {'code': 'TESTCODE'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ShoppingCart.objects.first().discountCode, self.discount_code)

        data = {'code': 'INVALID'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.discount_code.expiryDate = timezone.now() - timezone.timedelta(days=1)
        self.discount_code.save()
        data = {'code': 'TESTCODE'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_order_list_get(self):
        Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        url = reverse('order-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_order_create_post(self):
        CartItem.objects.create(cart=self.shopping_cart, product=self.product, quantity=2)
        url = reverse('order-create')
        data = {'shippingAddress': 'Test Shipping', 'billingAddress': 'Test Billing'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(self.product.stockLevel, 98)
        self.assertEqual(CartItem.objects.count(), 0)
        self.assertIsNone(ShoppingCart.objects.first().discountCode)

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_order_detail_get(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        url = reverse('order-detail', args=[order.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['shippingAddress'], "Test Shipping")

    def test_order_update_status_put(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.admin_token.key)
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        url = reverse('order-update-status', args=[order.pk])
        data = {'status': 'Shipped'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Order.objects.get(pk=order.pk).status, "Shipped")

    def test_order_update_status_put_unauthorized(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        url = reverse('order-update-status', args=[order.pk])
        data = {'status': 'Shipped'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Order.objects.get(pk=order.pk).status, 'Pending')

    def test_payment_detail_get(self):
        order = Order.objects.create(user=self.user_profile, shippingAddress="Test Shipping", billingAddress="Test Billing")
        payment = Payment.objects.create(order=order, user=self.user_profile, amount=100, paymentGateway="Test Gateway")
        url = reverse('payment-detail', args=[payment.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['amount'], '100.00')

    def test_review_create_post(self):
        url = reverse('review-create')
        data = {'product': self.product.pk, 'rating': 5, 'comment': 'Test Comment'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)

    def test_review_list_get(self):
        Review.objects.create(user=self.user_profile, product=self.product, rating=5, comment="Test Comment")
        url = reverse('review-list', args=[self.product.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_review_moderate_put(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.admin_token.key)
        review = Review.objects.create(user=self.user_profile, product=self.product, rating=5, comment="Test Comment")
        url = reverse('review-moderate', args=[review.pk])
        data = {'action': 'approve'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Review.objects.get(pk=review.pk).status, "approve")

    def test_review_moderate_put_unauthorized(self):
        review = Review.objects.create(user=self.user_profile, product=self.product, rating=5, comment="Test Comment")
        url = reverse('review-moderate', args=[review.pk])
        data = {'action': 'approve'}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Review