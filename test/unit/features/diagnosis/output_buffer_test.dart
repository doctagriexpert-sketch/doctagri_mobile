import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';

import 'package:doctagri/features/diagnosis/data/repositories/diagnosis_repository_impl.dart';

void main() {
  group('createOutputBuffer & readRawOutputValues', () {
    test('float32 ByteBuffer retourne exactement List<double>', () {
      final buffer = createOutputBuffer(TensorBufferKind.float32, 14);
      expect(buffer, isA<ByteBuffer>());

      final view = (buffer as ByteBuffer).asFloat32List();
      view[0] = 0.05;
      view[4] = 0.90;

      final values = readRawOutputValues(buffer, TensorBufferKind.float32, 14);
      expect(values, isA<List<double>>());
      expect(values.length, 14);
      expect(values[0], closeTo(0.05, 1e-6));
      expect(values[4], closeTo(0.90, 1e-6));
    });

    test('uint8 ByteBuffer déquantifie en List<double>', () {
      final buffer = createOutputBuffer(TensorBufferKind.uint8, 4);
      expect(buffer, isA<ByteBuffer>());

      final view = (buffer as ByteBuffer).asUint8List();
      view[0] = 0;
      view[1] = 128;
      view[2] = 255;

      final values = readRawOutputValues(
        buffer,
        TensorBufferKind.uint8,
        4,
        zeroPoint: 0,
        scale: 1 / 256,
      );
      expect(values, isA<List<double>>());
      expect(values.length, 4);
      expect(values[1], closeTo(0.5, 1e-6));
      expect(values[2], closeTo(255 / 256, 1e-6));
    });

    test('repli List<dynamic> produit bien un List<double> typé', () {
      final dynamic raw = <dynamic>[
        <dynamic>[0.1, 0.8, 0.1],
      ];
      final values = readRawOutputValues(raw, TensorBufferKind.nestedList, 3);
      expect(values, isA<List<double>>());
      expect(values, [0.1, 0.8, 0.1]);
    });
  });
}
