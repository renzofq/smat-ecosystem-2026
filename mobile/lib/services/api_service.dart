import 'dart:convert'; 
import 'package:http/http.dart' as http;
import '../models/estacion.dart'; 
import 'auth_service.dart';

class ApiService { 
  final String baseUrl = "http://localhost:8000";  
  
  // Instancia única compartida del servicio de autenticación
  final AuthService _authService = AuthService();

  Future<List<Estacion>> fetchEstaciones() async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/estaciones/'))
        .timeout(const Duration(seconds: 5)); 
        
      if (response.statusCode == 200) {
        // En Dart es seguro usar utf8.decode para evitar problemas con tildes o eñes de SQLite
        List jsonResponse = json.decode(utf8.decode(response.bodyBytes));
        return jsonResponse.map((data) => Estacion.fromJson(data)).toList();
      } else {
        throw Exception('Error del servidor: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('No se pudo conectar con SMAT. ¿Está el servidor activo?');
    }
  }

  Future<bool> crearEstacion(String nombre, String ubicacion) async {
    try {
      final token = await _authService.getToken();
      final response = await http.post(
        Uri.parse('$baseUrl/estaciones/'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
        },
        body: jsonEncode({'nombre': nombre, 'ubicacion': ubicacion}),
      ).timeout(const Duration(seconds: 5));

      // CORREGIDO: Tu FastAPI responde con 201 (Created) al registrar una estación
      return response.statusCode == 201;
    } catch (e) {
      print("Error al crear estación: $e");
      return false;
    }
  }

  Future<bool> eliminarEstacion(int id) async {
    try {
      final token = await _authService.getToken();
      final response = await http.delete(
        Uri.parse('$baseUrl/estaciones/$id'),
        headers: {'Authorization': 'Bearer $token'},
      ).timeout(const Duration(seconds: 5));

      // Dependiendo de cómo lo programes en FastAPI, suele ser 200 o 204
      return response.statusCode == 200 || response.statusCode == 204;
    } catch (e) {
      print("Error al eliminar estación: $e");
      return false;
    }
  }

  Future<bool> editarEstacion(int id, String nombre, String ubicacion) async {
    try {
      final token = await _authService.getToken();
      final response = await http.put(
        Uri.parse('$baseUrl/estaciones/$id'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
        },
        body: jsonEncode({'nombre': nombre, 'ubicacion': ubicacion}),
      ).timeout(const Duration(seconds: 5));

      return response.statusCode == 200;
    } catch (e) {
      print("Error al editar estación: $e");
      return false;
    }
  }
  Future<List<Map<String, dynamic>>> fetchLecturas() async {
  try {
    final response = await http.get(Uri.parse('$baseUrl/lecturas'))
        .timeout(const Duration(seconds: 5));

    if (response.statusCode == 200) {
      List jsonResponse = json.decode(utf8.decode(response.bodyBytes));
      return List<Map<String, dynamic>>.from(jsonResponse);
    } else {
      throw Exception('Error del servidor: ${response.statusCode}');
    }
  } catch (e) {
    throw Exception('Error al conectar por lecturas: $e');
    }
  }
}
