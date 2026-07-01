import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
class AuthService {
  final String baseUrl = "http://localhost:8000";
  Future<bool> login(String username, String password) async {
    try {
      // Corregido: Enviamos el cuerpo (body) y las cabeceras (headers) correctas
      final response = await http.post(
        Uri.parse('$baseUrl/token'),
        headers: {
          "Content-Type": "application/x-www-form-urlencoded", // Requisito de FastAPI OAuth2
        },
        body: {
          "username": username.trim(),
          "password": password,
        },
      ).timeout(const Duration(seconds: 10)); // Si pasan 10 segundos sin responder, corta la espera

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final String token = data['access_token'];
        
        // Guardar token en el almacenamiento del teléfono
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('jwt_token', token);
        return true;
      }
      
      print("Error de login. Código de estado: ${response.statusCode}");
      return false;
      
    } catch (e) {
      // Si el servidor está apagado o la IP está mal, caerá aquí en vez de quedarse cargando
      print("Error crítico en el login de Flutter: $e");
      return false; 
    }
  }
  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('jwt_token');
  }
  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('jwt_token');
  }
}
