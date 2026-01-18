import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  KeyboardAvoidingView,
  Platform,
  Image,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import api from '../utils/api';

export default function BookServiceScreen() {
  const router = useRouter();
  const params = useLocalSearchParams();
  const [service, setService] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Form states
  const [applianceBrand, setApplianceBrand] = useState('');
  const [applianceModel, setApplianceModel] = useState('');
  const [issueDescription, setIssueDescription] = useState('');
  const [issuePhotos, setIssuePhotos] = useState<string[]>([]);
  const [preferredDate, setPreferredDate] = useState('');
  const [preferredTime, setPreferredTime] = useState('');
  const [address, setAddress] = useState('');
  const [city, setCity] = useState('');
  const [pincode, setPincode] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('cod');

  useEffect(() => {
    loadService();
    requestPermissions();
  }, []);

  const requestPermissions = async () => {
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert(
        'Permission Required',
        'Camera roll permissions are required to upload photos.'
      );
    }
  };

  const loadService = async () => {
    try {
      const response = await api.get(`/services/${params.serviceId}`);
      setService(response.data);
    } catch (error) {
      console.error('Error loading service:', error);
      Alert.alert('Error', 'Failed to load service details');
    } finally {
      setLoading(false);
    }
  };

  const pickImage = async () => {
    if (issuePhotos.length >= 3) {
      Alert.alert('Limit Reached', 'You can upload maximum 3 photos');
      return;
    }

    try {
      const result = await ImagePicker.launchImagePickerAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: true,
        aspect: [4, 3],
        quality: 0.5,
        base64: true,
      });

      if (!result.canceled && result.assets[0].base64) {
        const base64Image = `data:image/jpeg;base64,${result.assets[0].base64}`;
        setIssuePhotos([...issuePhotos, base64Image]);
      }
    } catch (error) {
      console.error('Error picking image:', error);
      Alert.alert('Error', 'Failed to pick image');
    }
  };

  const removePhoto = (index: number) => {
    setIssuePhotos(issuePhotos.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    // Validation
    if (!applianceBrand || !issueDescription || !preferredDate || !preferredTime || !address || !city || !pincode) {
      Alert.alert('Error', 'Please fill in all required fields');
      return;
    }

    setSubmitting(true);
    try {
      const response = await api.post('/bookings', {
        service_id: params.serviceId,
        appliance_brand: applianceBrand,
        appliance_model: applianceModel,
        issue_description: issueDescription,
        issue_photos: issuePhotos,
        preferred_date: preferredDate,
        preferred_time: preferredTime,
        address,
        city,
        pincode,
        payment_method: paymentMethod,
      });

      Alert.alert(
        'Success',
        'Your service booking has been created successfully!',
        [
          {
            text: 'OK',
            onPress: () => router.replace('/(tabs)/bookings'),
          },
        ]
      );
    } catch (error: any) {
      console.error('Error creating booking:', error);
      Alert.alert('Error', error.response?.data?.detail || 'Failed to create booking');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#4A90E2" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Ionicons name="arrow-back" size={24} color="#333" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Book Service</Text>
        <View style={{ width: 24 }} />
      </View>

      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardView}
      >
        <ScrollView style={styles.content}>
          <View style={styles.serviceInfo}>
            <Text style={styles.serviceName}>{service?.name}</Text>
            <Text style={styles.servicePrice}>Starting at ₹{service?.base_price}</Text>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Appliance Details</Text>
            <TextInput
              style={styles.input}
              placeholder="Brand Name *"
              value={applianceBrand}
              onChangeText={setApplianceBrand}
            />
            <TextInput
              style={styles.input}
              placeholder="Model Number (Optional)"
              value={applianceModel}
              onChangeText={setApplianceModel}
            />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Issue Description *</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Describe the issue in detail..."
              value={issueDescription}
              onChangeText={setIssueDescription}
              multiline
              numberOfLines={4}
              textAlignVertical="top"
            />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Issue Photos (Optional)</Text>
            <Text style={styles.sectionNote}>Upload up to 3 photos</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <View style={styles.photoContainer}>
                {issuePhotos.map((photo, index) => (
                  <View key={index} style={styles.photoWrapper}>
                    <Image source={{ uri: photo }} style={styles.photo} />
                    <TouchableOpacity
                      style={styles.removeButton}
                      onPress={() => removePhoto(index)}
                    >
                      <Ionicons name="close-circle" size={24} color="#E74C3C" />
                    </TouchableOpacity>
                  </View>
                ))}
                {issuePhotos.length < 3 && (
                  <TouchableOpacity style={styles.addPhotoButton} onPress={pickImage}>
                    <Ionicons name="camera" size={32} color="#4A90E2" />
                    <Text style={styles.addPhotoText}>Add Photo</Text>
                  </TouchableOpacity>
                )}
              </View>
            </ScrollView>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Preferred Schedule *</Text>
            <TextInput
              style={styles.input}
              placeholder="Date (DD/MM/YYYY)"
              value={preferredDate}
              onChangeText={setPreferredDate}
            />
            <TextInput
              style={styles.input}
              placeholder="Time (e.g., 10:00 AM - 12:00 PM)"
              value={preferredTime}
              onChangeText={setPreferredTime}
            />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Service Address *</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Full address with landmark"
              value={address}
              onChangeText={setAddress}
              multiline
              numberOfLines={3}
              textAlignVertical="top"
            />
            <TextInput
              style={styles.input}
              placeholder="City"
              value={city}
              onChangeText={setCity}
            />
            <TextInput
              style={styles.input}
              placeholder="Pincode"
              value={pincode}
              onChangeText={setPincode}
              keyboardType="numeric"
              maxLength={6}
            />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Payment Method *</Text>
            <View style={styles.paymentOptions}>
              <TouchableOpacity
                style={[
                  styles.paymentOption,
                  paymentMethod === 'cod' && styles.paymentOptionActive,
                ]}
                onPress={() => setPaymentMethod('cod')}
              >
                <Ionicons
                  name="cash-outline"
                  size={24}
                  color={paymentMethod === 'cod' ? '#4A90E2' : '#666'}
                />
                <Text
                  style={[
                    styles.paymentOptionText,
                    paymentMethod === 'cod' && styles.paymentOptionTextActive,
                  ]}
                >
                  Cash on Service
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[
                  styles.paymentOption,
                  paymentMethod === 'online' && styles.paymentOptionActive,
                ]}
                onPress={() => setPaymentMethod('online')}
              >
                <Ionicons
                  name="card-outline"
                  size={24}
                  color={paymentMethod === 'online' ? '#4A90E2' : '#666'}
                />
                <Text
                  style={[
                    styles.paymentOptionText,
                    paymentMethod === 'online' && styles.paymentOptionTextActive,
                  ]}
                >
                  Online Payment
                </Text>
              </TouchableOpacity>
            </View>
          </View>

          <TouchableOpacity
            style={[styles.submitButton, submitting && styles.submitButtonDisabled]}
            onPress={handleSubmit}
            disabled={submitting}
          >
            {submitting ? (
              <ActivityIndicator color="#FFF" />
            ) : (
              <Text style={styles.submitButtonText}>Confirm Booking</Text>
            )}
          </TouchableOpacity>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 24,
    paddingVertical: 16,
    backgroundColor: '#FFF',
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
  },
  keyboardView: {
    flex: 1,
  },
  content: {
    flex: 1,
    paddingHorizontal: 24,
    paddingBottom: 24,
  },
  serviceInfo: {
    backgroundColor: '#4A90E2',
    padding: 20,
    borderRadius: 12,
    marginVertical: 16,
  },
  serviceName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFF',
    marginBottom: 8,
  },
  servicePrice: {
    fontSize: 16,
    color: '#FFF',
    opacity: 0.9,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 12,
  },
  sectionNote: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
  },
  input: {
    backgroundColor: '#FFF',
    borderWidth: 1,
    borderColor: '#DDD',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    fontSize: 16,
    color: '#333',
    marginBottom: 12,
  },
  textArea: {
    minHeight: 100,
    paddingTop: 14,
  },
  photoContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  photoWrapper: {
    position: 'relative',
  },
  photo: {
    width: 100,
    height: 100,
    borderRadius: 12,
  },
  removeButton: {
    position: 'absolute',
    top: -8,
    right: -8,
    backgroundColor: '#FFF',
    borderRadius: 12,
  },
  addPhotoButton: {
    width: 100,
    height: 100,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#4A90E2',
    borderStyle: 'dashed',
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F0F7FF',
  },
  addPhotoText: {
    fontSize: 12,
    color: '#4A90E2',
    marginTop: 8,
    fontWeight: '600',
  },
  paymentOptions: {
    flexDirection: 'row',
    gap: 12,
  },
  paymentOption: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: '#FFF',
    borderWidth: 2,
    borderColor: '#DDD',
    borderRadius: 12,
    paddingVertical: 16,
  },
  paymentOptionActive: {
    borderColor: '#4A90E2',
    backgroundColor: '#F0F7FF',
  },
  paymentOptionText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '600',
  },
  paymentOptionTextActive: {
    color: '#4A90E2',
  },
  submitButton: {
    backgroundColor: '#4A90E2',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 32,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: '#FFF',
    fontSize: 18,
    fontWeight: 'bold',
  },
});
